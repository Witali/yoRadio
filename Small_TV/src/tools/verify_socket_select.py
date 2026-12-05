"""Require the socket-only SDK select wrapper, with no generic VFS allocations."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def tail_target(code, address):
    """Accept only an RV32 tail jump that preserves all five select arguments."""
    if len(code) == 2:
        word = int.from_bytes(code, 'little')
        if word & 0xe003 == 0xa001:
            offset = (((word >> 12) & 1) << 11 | ((word >> 11) & 1) << 4 |
                      ((word >> 9) & 3) << 8 | ((word >> 8) & 1) << 10 |
                      ((word >> 7) & 1) << 6 | ((word >> 6) & 1) << 7 |
                      ((word >> 3) & 7) << 1 | ((word >> 2) & 1) << 5)
            return (address + signed(offset, 12)) & 0xffffffff
    if len(code) == 4:
        word = int.from_bytes(code, 'little')
        if word & 0xfff == 0x06f:
            offset = (((word >> 31) & 1) << 20 | ((word >> 21) & 0x3ff) << 1 |
                      ((word >> 20) & 1) << 11 | ((word >> 12) & 0xff) << 12)
            return (address + signed(offset, 21)) & 0xffffffff
    if len(code) == 8:
        first, second = (int.from_bytes(code[i:i+4], 'little') for i in (0, 4))
        scratch = (first >> 7) & 31
        if (first & 0x7f == 0x17 and scratch in (5, 6, 7, 28, 29, 30, 31) and
                second & 0x707f == 0x67 and (second >> 7) & 31 == 0 and
                (second >> 15) & 31 == scratch):
            return (address + signed(first & 0xfffff000, 32) + signed(second >> 20, 12)) & 0xfffffffe
    raise ValueError('select is not a bounded argument-preserving tail wrapper')


def verify(elf_path, app_path, sdkconfig):
    """Bind the actual linked wrapper, image/ELF and explicit build configuration."""
    from elftools.elf.elffile import ELFFile
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    text = sdkconfig.read_text(encoding='utf-8-sig')
    if (re.search(r'^CONFIG_VFS_SUPPORT_SELECT=y$', text, re.M) or not
            re.search(r'^(# CONFIG_VFS_SUPPORT_SELECT is not set|CONFIG_VFS_SUPPORT_SELECT=n)$', text, re.M)):
        raise ValueError('Socket-only select configuration is not explicit')
    with elf_path.open('rb') as stream:
        elf = ELFFile(stream)
        if elf.elfclass != 32 or not elf.little_endian or elf['e_machine'] != 'EM_RISCV':
            raise ValueError('Expected little-endian RV32 ELF')
        symbols = {s.name: s for s in elf.get_section_by_name('.symtab').iter_symbols()
                   if s.name in ('select', 'lwip_select')}
        if set(symbols) != {'select', 'lwip_select'}:
            raise ValueError('Missing socket select symbols')
        wrapper, target = symbols['select'], symbols['lwip_select']['st_value']
        section = elf.get_section(wrapper['st_shndx'])
        offset = wrapper['st_value'] - section['sh_addr']
        code = section.data()[offset:offset + wrapper['st_size']]
        if not target or target == wrapper['st_value'] or tail_target(code, wrapper['st_value']) != target:
            raise ValueError('select does not tail-call the linked lwip_select')
    elf_sha = digest(elf_path)
    if app_path.read_bytes()[176:208] != bytes.fromhex(elf_sha):
        raise ValueError('Application and inspected ELF differ')
    return dict(passed=True, elf_sha256=elf_sha, app_sha256=digest(app_path),
                sdkconfig_sha256=hashlib.sha256(text.encode('utf-8')).hexdigest(),
                sdkconfig_hash_format='UTF-8 LF', wrapper_address=wrapper['st_value'],
                target_address=target, wrapper_hex=code.hex(),
                verifier_sha256=digest(Path(__file__)),
                scope='Linked socket-only select tail wrapper; no VFS descriptor-array allocations.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('elf', 'app', 'sdkconfig', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.elf, args.app, args.sdkconfig)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'passed': True, 'wrapper_hex': result['wrapper_hex']}))


if __name__ == '__main__':
    main()
