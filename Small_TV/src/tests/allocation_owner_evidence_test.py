"""Reject false ownership/leak evidence using actual QEMU metadata and mutations."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from runtime_allocation_owners import AllocationOwners, owner_layout
from runtime_heap_topology import HeapTopology


def memory_image(row):
    """Allow only bytes actually captured by the selected owner metadata reads."""
    memory = {}
    for address, size, data in row['reads']:
        raw = bytes.fromhex(data)
        if len(raw) != size:
            raise ValueError('Wrong fixture read width')
        for offset, byte in enumerate(raw):
            at = address + offset
            if at in memory and memory[at] != byte:
                raise ValueError('Inconsistent stopped metadata fixture')
            memory[at] = byte
    return memory


class OwnerEvidenceTests(unittest.TestCase):
    def sample(self, shot, memory=None):
        image = memory if memory is not None else memory_image(shot['allocation_owners'])
        def read(address, size):
            return bytes(image[address + at] for at in range(size))
        return self.owners.sample(read, shot, self.topology, shot['allocation_owners']['httpd_root'])

    @staticmethod
    def put(image, address, value):
        image.update({address + at: byte for at, byte in enumerate(value.to_bytes(4, 'little'))})

    def test_real_transcripts_replay(self):
        for shot in self.shots:
            self.owners.validate(shot, self.topology)

    def test_unknown_elf_rejected_before_parsing_or_guest_reads(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'unreviewed.elf'
            path.write_bytes(b'not an ELF and no guest reads permitted')
            with self.assertRaisesRegex(ValueError, 'not qualified'):
                owner_layout(path)

    def test_changed_layout_is_rejected(self):
        layout = copy.deepcopy(self.owners.layout)
        layout['structures']['sys_timeo']['fields']['next']['offset'] = 16
        with self.assertRaises(ValueError):
            AllocationOwners(layout)

    def test_missing_extra_and_reordered_reads_are_rejected(self):
        for mutation in ('missing', 'extra', 'reordered'):
            shot = copy.deepcopy(self.shots[0]);reads = shot['allocation_owners']['reads']
            if mutation == 'missing': reads.pop()
            elif mutation == 'extra': reads.append(reads[0])
            else: reads[0], reads[1] = reads[1], reads[0]
            with self.assertRaises(ValueError, msg=mutation):
                self.owners.validate(shot, self.topology)

    def test_forged_owner_size_capacity_and_kind_are_rejected(self):
        for key, value in (('capacity_bytes', 999), ('requested_bytes', 999), ('kind', 'invented-owner')):
            shot = copy.deepcopy(self.shots[0])
            shot['allocation_owners']['allocations'][0][key] = value
            with self.assertRaises(ValueError, msg=key):
                self.owners.validate(shot, self.topology)

    def test_cyclic_timeout_list_is_rejected(self):
        shot = self.shots[0];image = memory_image(shot['allocation_owners'])
        timeout = next(x for x in shot['allocation_owners']['allocations'] if x['kind'] == 'lwip-timeout')
        offset = self.owners.layout['structures']['sys_timeo']['fields']['next']['offset']
        self.put(image, timeout['pointer'] + offset, timeout['pointer'])
        with self.assertRaisesRegex(ValueError, 'timeout list'):
            self.sample(shot, image)

    def test_busy_nvs_is_unknown_not_empty_observed(self):
        shot = self.shots[0];image = memory_image(shot['allocation_owners']);layout = self.owners.layout
        root = layout['symbols']['_ZN3nvs4Lock10mSemaphoreE']['address']
        mutex = int.from_bytes(bytes(image[root + n] for n in range(4)), 'little')
        fields = layout['structures']['QueueDefinition']['fields']
        self.put(image, mutex + fields['u.xSemaphore.xMutexHolder']['offset'],
                 shot['allocation_owners']['httpd_root']['task_pointer'])
        self.put(image, mutex + fields['uxMessagesWaiting']['offset'], 0)
        row = self.sample(shot, image)
        self.assertFalse(row['actors']['nvs']['observed'])
        self.assertEqual(row['actors']['nvs']['reason'], 'nvs-mutex-held')
        self.assertFalse(any(x['kind'] == 'nvs-hash-cache' for x in row['allocations']))
        self.assertTrue(row['actors']['lwip']['observed'])

    def test_duplicate_httpd_nvs_ownership_is_rejected(self):
        shot = next(x for x in self.shots if x['allocation_owners']['actors']['httpd']['observed'])
        row = shot['allocation_owners'];image = memory_image(row)
        block = next(x for x in row['allocations'] if x['kind'] == 'nvs-hash-cache')
        fields = self.owners.layout['structures']['httpd_data']['fields'];hd = row['httpd_root']['data_pointer']
        self.put(image, hd + fields['hd_req_aux.scratch']['offset'], block['pointer'])
        self.put(image, hd + fields['hd_req_aux.scratch_cur_size']['offset'], 128)
        with self.assertRaisesRegex(ValueError, 'aliases'):
            self.sample(shot, image)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--app', type=Path, required=True)
    parser.add_argument('--rom', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    OwnerEvidenceTests.owners = AllocationOwners(owner_layout(args.app))
    OwnerEvidenceTests.topology = HeapTopology(args.rom, args.app)
    raw_journal = (args.run / 'events.jsonl').read_bytes()
    OwnerEvidenceTests.shots = [e['data'] for e in map(json.loads, raw_journal.splitlines())
                                if e['kind'] == 'snapshot']
    if not OwnerEvidenceTests.shots:
        raise ValueError('No real owner snapshots')
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(OwnerEvidenceTests))
    report = {'passed': result.wasSuccessful(), 'cases': result.testsRun, 'failures': len(result.failures),
              'errors': len(result.errors), 'skipped': len(result.skipped),
              'elf_sha256': OwnerEvidenceTests.owners.layout['elf_sha256'],
              'journal_sha256': hashlib.sha256(raw_journal).hexdigest(),
              'test_source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'observer_source_sha256': hashlib.sha256(Path(__file__).with_name('runtime_allocation_owners.py').read_bytes()).hexdigest(),
              'real_snapshots': len(OwnerEvidenceTests.shots)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
