"""Identify selected live allocations through typed SDK owner references.

Read only selected pointers, list links, counts and allocator metadata. Neither
NVS keys/values nor HTTP/packet contents are inspected. An unavailable actor is
reported as busy, never as an empty owner inventory.
"""
import hashlib
from pathlib import Path

from runtime_memory import RAM, MemorySnapshot, size_of
from runtime_tcp_allocations import AllocationIndex
from runtime_tcp_gate import tcp_gate_layout

QUALIFIED_ELFS = frozenset(('b8b831672455a13c7a74b56e2da5e1de05b064e8a17cd98ca84142d121749308',))
SYMBOLS = ('_ZN3nvs19NVSPartitionManager8instanceE', '_ZN3nvs4Lock10mSemaphoreE',
           'next_timeout', 'pxCurrentTCBs', 'httpd_thread')
PATHS = {
    'sys_timeo': ('next', 'h'),
    'NVSPartitionManager': tuple('nvs_storage_list.' + x for x in ('mFirst', 'mLast', 'mSize')),
    'Storage': ('mPrev', 'mNext') + tuple('mPageManager.' + group + '.' + x
                     for group in ('mPageList', 'mFreePageList') for x in ('mFirst', 'mLast', 'mSize')),
    'Page': ('mPrev', 'mNext') + tuple('mHashList.mBlockList.' + x for x in ('mFirst', 'mLast', 'mSize')),
    'HashListBlock': ('mPrev', 'mNext', 'mCount'),
    'QueueDefinition': ('pcHead', 'uxItemSize', 'uxMessagesWaiting', 'u.xSemaphore.xMutexHolder'),
    'httpd_data': ('hd_td.handle', 'hd_req_aux.scratch', 'hd_req_aux.scratch_cur_size'),
    'tskTaskControlBlock': ('xEventListItem.pxContainer', 'xEventListItem.pvOwner'),
}


def owner_layout(path):
    """Resolve member paths through actual DWARF types, including C++ bases."""
    from elftools.elf.elffile import ELFFile
    path = Path(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest not in QUALIFIED_ELFS:
        raise ValueError('Allocation ownership is not qualified for this ELF')
    with path.open('rb') as stream:
        elf = ELFFile(stream)
        if elf.elfclass != 32 or not elf.little_endian or elf['e_machine'] != 'EM_RISCV':
            raise ValueError('Expected little-endian RV32 owners')
        symbols = {s.name: {'address': s['st_value'], 'size': s['st_size']}
                   for s in elf.get_section_by_name('.symtab').iter_symbols() if s.name in SYMBOLS}
        functions = {s['st_value']: s.name for s in elf.get_section_by_name('.symtab').iter_symbols()
                     if s['st_info']['type'] == 'STT_FUNC' and s['st_size']}

        def bare(die):
            for _ in range(24):
                if die.tag not in ('DW_TAG_typedef', 'DW_TAG_const_type', 'DW_TAG_volatile_type'):
                    return die
                die = die.get_DIE_from_attribute('DW_AT_type')
            raise ValueError('Recursive observed type')

        def member(die, name, depth=0):
            if depth > 12:
                raise ValueError('Recursive observed inheritance')
            die = bare(die)
            found = []
            for child in die.iter_children():
                attr = child.attributes.get('DW_AT_name')
                offset = child.attributes.get('DW_AT_data_member_location')
                # Union member offsets may be omitted, meaning zero.
                location = offset.value if offset else 0
                if type(location) is not int:
                    raise ValueError('Nonconstant owner member location')
                if child.tag == 'DW_TAG_member' and attr and attr.value.decode() == name:
                    if 'DW_AT_external' not in child.attributes:
                        found.append((location, bare(child.get_DIE_from_attribute('DW_AT_type'))))
                elif child.tag == 'DW_TAG_inheritance':
                    nested = member(child.get_DIE_from_attribute('DW_AT_type'), name, depth + 1)
                    found.extend((location + at, target) for at, target in nested)
            return found

        structures = {}
        for cu in elf.get_dwarf_info().iter_CUs():
            for die in cu.iter_DIEs():
                attr = die.attributes.get('DW_AT_name')
                name = attr.value.decode(errors='replace') if attr else ''
                if (name not in PATHS or name in structures or 'DW_AT_byte_size' not in die.attributes or
                        die.tag not in ('DW_TAG_class_type', 'DW_TAG_structure_type')):
                    continue
                fields = {}
                for path_name in PATHS[name]:
                    target, offset = die, 0
                    for key in path_name.split('.'):
                        matches = member(target, key)
                        if len(matches) != 1:
                            raise ValueError('Ambiguous/missing owner field: ' + name + '.' + path_name)
                        at, target = matches[0]
                        offset += at
                    fields[path_name] = {'offset': offset, 'size': size_of(target)}
                structures[name] = {'size': size_of(die), 'fields': fields}
            if len(structures) == len(PATHS):
                break
    result = {'elf_sha256': digest, 'symbols': symbols, 'structures': structures,
              'functions': {str(k): v for k, v in functions.items()}, 'task_wait_layout': tcp_gate_layout(path)}
    AllocationOwners(result)
    return result


class AllocationOwners:
    """Bind a reachable owner to an actual live allocation at the same stop."""
    def __init__(self, layout):
        self.layout = layout
        if layout['elf_sha256'] not in QUALIFIED_ELFS or set(layout['symbols']) != set(SYMBOLS):
            raise ValueError('Unqualified owner layout')
        if layout['task_wait_layout']['elf_sha256'] != layout['elf_sha256']:
            raise ValueError('Owner and task-wait ELF identities differ')
        for name, paths in PATHS.items():
            struct = layout['structures'][name]
            if set(struct['fields']) != set(paths) or not 0 < struct['size'] <= 1024:
                raise ValueError('Invalid owner structure')
            for row in struct['fields'].values():
                if (type(row['offset']) is not int or row['size'] != 4 or row['offset'] % 4 or
                        not 0 <= row['offset'] <= struct['size'] - 4):
                    raise ValueError('Invalid owner scalar field')
        for name, symbol in layout['symbols'].items():
            if name != 'httpd_thread':
                self.extent(symbol['address'], 4)
                if symbol['size'] != 4:
                    raise ValueError('Invalid owner root symbol')
        if layout['structures']['sys_timeo']['size'] != 16 or layout['structures']['HashListBlock']['size'] != 128:
            raise ValueError('Changed allocation request ABI')

    @staticmethod
    def extent(address, size):
        if (type(address) is not int or address % 4 or type(size) is not int or not 0 < size <= 1024 or
                not any(lo <= address < address + size <= hi for lo, hi in RAM)):
            raise ValueError('Owner metadata outside bounded SRAM')

    def sample(self, read, snapshot, topology, httpd_root):
        """Observe independent actors only when their own synchronization permits it."""
        index = AllocationIndex(topology, snapshot)
        rows, reads, actors = [], [], {}

        def number(address):
            self.extent(address, 4)
            data = read(address, 4)
            if len(data) != 4:
                raise ValueError('Short owner metadata read')
            reads.append([address, 4, data.hex()])
            return int.from_bytes(data, 'little')

        def symbol(name):
            return number(self.layout['symbols'][name]['address'])

        def field(kind, pointer, key):
            structure = self.layout['structures'][kind]
            index.containing(pointer, structure['size'])
            return number(pointer + structure['fields'][key]['offset'])

        def claim(kind, pointer, requested, **metadata):
            base = index.claim(kind, pointer, requested)
            block = index.containing(pointer, requested)
            rows.append({'kind': kind, 'pointer': base, 'requested_bytes': requested,
                         'capacity_bytes': block['capacity'], 'header_bytes': block['header_bytes'],
                         'padding_bytes': block['capacity'] - requested, **metadata})

        # lwIP timeouts share TCP/IP actor ownership with the verified PCB lists.
        quiet = snapshot['tcp_topology']['observed']
        actors['lwip'] = {'observed': quiet, 'reason': snapshot['tcp_topology']['gate']['reason']}
        if quiet:
            pointer, seen = symbol('next_timeout'), set()
            while pointer:
                if pointer in seen or len(seen) >= 64:
                    raise ValueError('Cyclic or oversized lwIP timeout list')
                seen.add(pointer)
                handler = field('sys_timeo', pointer, 'h')
                if str(handler) not in self.layout['functions']:
                    raise ValueError('Unknown linked timeout handler')
                claim('lwip-timeout', pointer, 16, handler=self.layout['functions'][str(handler)])
                pointer = field('sys_timeo', pointer, 'next')

        mutex = symbol('_ZN3nvs4Lock10mSemaphoreE')
        if not mutex:
            actors['nvs'] = {'observed': False, 'reason': 'lock-not-initialized'}
        else:
            if field('QueueDefinition', mutex, 'pcHead') or field('QueueDefinition', mutex, 'uxItemSize'):
                raise ValueError('NVS lock is not the qualified FreeRTOS mutex')
            holder = field('QueueDefinition', mutex, 'u.xSemaphore.xMutexHolder')
            tokens = field('QueueDefinition', mutex, 'uxMessagesWaiting')
            actors['nvs'] = {'observed': not holder and tokens == 1,
                             'reason': 'nvs-mutex-unheld' if not holder and tokens == 1 else 'nvs-mutex-held'}
        if actors['nvs']['observed']:
            manager = symbol('_ZN3nvs19NVSPartitionManager8instanceE')
            if not manager:
                raise ValueError('NVS manager missing after mutex initialization')

            def linked(kind, owner, prefix, maximum):
                first = field(kind, owner, prefix + '.mFirst')
                last = field(kind, owner, prefix + '.mLast')
                count = field(kind, owner, prefix + '.mSize')
                if count > maximum or bool(first) != bool(count) or bool(last) != bool(count):
                    raise ValueError('Invalid owner list count')
                return first, last, count

            storage, last_storage, storage_count = linked('NVSPartitionManager', manager, 'nvs_storage_list', 8)
            previous, seen_storage = 0, set()
            for _ in range(storage_count):
                if storage in seen_storage or not storage:
                    raise ValueError('Cyclic/short NVS storage list')
                seen_storage.add(storage)
                index.containing(storage, self.layout['structures']['Storage']['size'])
                if field('Storage', storage, 'mPrev') != previous:
                    raise ValueError('NVS storage back link differs')
                seen_pages = set()
                for group in ('mPageList', 'mFreePageList'):
                    page, last_page, page_count = linked('Storage', storage, 'mPageManager.' + group, 64)
                    prev_page = 0
                    for _ in range(page_count):
                        if page in seen_pages or not page or field('Page', page, 'mPrev') != prev_page:
                            raise ValueError('Cyclic/short NVS page list or back link')
                        seen_pages.add(page)
                        block, last_block, count = linked('Page', page, 'mHashList.mBlockList', 5)
                        prev_block, seen_blocks = 0, set()
                        for _ in range(count):
                            if not block or block in seen_blocks or field('HashListBlock', block, 'mPrev') != prev_block:
                                raise ValueError('Cyclic/short NVS hash list or back link')
                            seen_blocks.add(block)
                            entries = field('HashListBlock', block, 'mCount')
                            if not 1 <= entries <= 29:
                                raise ValueError('Invalid NVS cache block fill')
                            claim('nvs-hash-cache', block, 128, page=page, entries_appended=entries)
                            prev_block, block = block, field('HashListBlock', block, 'mNext')
                        if block or prev_block != last_block:
                            raise ValueError('NVS cache tail differs')
                        prev_page, page = page, field('Page', page, 'mNext')
                    if page or prev_page != last_page:
                        raise ValueError('NVS page tail differs')
                previous, storage = storage, field('Storage', storage, 'mNext')
            if storage or previous != last_storage:
                raise ValueError('NVS storage tail differs')

        hd, task = httpd_root['data_pointer'], httpd_root['task_pointer']
        if field('httpd_data', hd, 'hd_td.handle') != task:
            raise ValueError('HTTPD root no longer belongs to the captured task')
        current = symbol('pxCurrentTCBs')
        wait = field('tskTaskControlBlock', task, 'xEventListItem.pxContainer')
        if current == task or not wait:
            actors['httpd'] = {'observed': False, 'reason': 'httpd-running-or-not-event-blocked'}
        else:
            reader = MemorySnapshot(lambda address, size: self._list_read(read, reads, address, size),
                                    self.layout['task_wait_layout'])
            if (field('tskTaskControlBlock', task, 'xEventListItem.pvOwner') != task or
                    task not in reader.task_list(wait)):
                raise ValueError('HTTPD event waiting list does not own the captured task')
            actors['httpd'] = {'observed': True, 'reason': 'httpd-blocked-on-event'}
            pointer = field('httpd_data', hd, 'hd_req_aux.scratch')
            requested = field('httpd_data', hd, 'hd_req_aux.scratch_cur_size')
            if bool(pointer) != bool(requested) or requested > 1024:
                raise ValueError('Inconsistent HTTPD scratch pointer/size')
            if pointer:
                claim('httpd-parser-scratch', pointer, requested)
        return {'elf_sha256': self.layout['elf_sha256'], 'label': snapshot['label'],
                'guest_seconds': snapshot['guest_seconds'], 'httpd_root': httpd_root,
                'actors': actors, 'reads': reads, 'allocations': sorted(rows, key=lambda x: x['pointer'])}

    def _list_read(self, read, transcript, address, size):
        self.extent(address, size)
        data = read(address, size)
        if len(data) != size:
            raise ValueError('Short owner task list read')
        transcript.append([address, size, data.hex()])
        return data

    def validate(self, snapshot, topology):
        """Recompute the owner claims from the exact bounded read transcript."""
        data = snapshot['allocation_owners']
        reads, cursor = data['reads'], 0
        if not isinstance(reads, list) or len(reads) > 4096:
            raise ValueError('Unbounded owner transcript')

        def read(address, size):
            nonlocal cursor
            if cursor >= len(reads) or reads[cursor][:2] != [address, size]:
                raise ValueError('Missing or reordered owner metadata')
            raw = bytes.fromhex(reads[cursor][2])
            cursor += 1
            return raw

        expected = self.sample(read, snapshot, topology, data['httpd_root'])
        if cursor != len(reads) or expected != data:
            raise ValueError('Owner claims differ from typed metadata replay')
