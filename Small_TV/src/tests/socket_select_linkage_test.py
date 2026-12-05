"""Reject a select wrapper with extra work, argument writes or a return call."""
from pathlib import Path
import argparse
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from verify_socket_select import tail_target


class TailTests(unittest.TestCase):
    def test_direct_forward_and_backward_jump(self):
        for offset in (256, -256, 1048574, -1048576):
            value = offset & ((1 << 21) - 1)
            word = (0x6f | ((value >> 20) & 1) << 31 | ((value >> 1) & 0x3ff) << 21 |
                    ((value >> 11) & 1) << 20 | ((value >> 12) & 0xff) << 12)
            self.assertEqual(tail_target(word.to_bytes(4, 'little'), 0x42020000),
                             (0x42020000 + offset) & 0xffffffff)

    def test_compressed_forward_and_backward_jump(self):
        for code, offset in ((bytes.fromhex('09a0'), 2), (bytes.fromhex('fdbf'), -2)):
            self.assertEqual(tail_target(code, 0x42020000), 0x42020000 + offset)

    def test_pc_relative_tail_jump(self):
        self.assertEqual(tail_target(bytes.fromhex('1733000067000301'), 0x42020000), 0x42023010)

    def test_link_register_call_is_not_a_tail_jump(self):
        with self.assertRaises(ValueError):
            tail_target(bytes.fromhex('ef000000'), 0x42020000)

    def test_argument_register_scratch_is_rejected(self):
        with self.assertRaises(ValueError):
            tail_target(bytes.fromhex('1735000067000501'), 0x42020000)

    def test_extra_instruction_and_truncation_are_rejected(self):
        for code in (b'', b'\x01', bytes.fromhex('6f0000000100'), bytes.fromhex('01006f000000')):
            with self.subTest(code=code), self.assertRaises(ValueError):
                tail_target(code, 0x42020000)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TailTests))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(dict(passed=result.wasSuccessful(), cases=result.testsRun,
            failures=len(result.failures), errors=len(result.errors))) + '\n', encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)
