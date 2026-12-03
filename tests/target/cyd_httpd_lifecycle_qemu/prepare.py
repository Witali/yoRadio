"""Stage the full-app HTTPD lifecycle fixture, optionally with a stalled asset."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--spiffsgen', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--large-static', action='store_true')
    args = parser.parse_args()
    prepare = Path(__file__).resolve().parent.parent / 'cyd_full_app_openeth_qemu' / 'prepare.py'
    subprocess.run([sys.executable, '-B', str(prepare), '--build', str(args.build),
                    '--spiffsgen', str(args.spiffsgen), '--output', str(args.output)], check=True)
    if args.large_static:
        output = args.output.resolve(strict=True)
        assets = output / 'assets'
        (assets / 'www/lifecycle-large.bin').write_bytes(bytes(range(256)) * 1024)
        subprocess.run([sys.executable, '-B', str(args.spiffsgen.resolve(strict=True)),
                        '0x90000', str(assets), str(output / 'spiffs.bin'), '--page-size=256',
                        '--obj-name-len=32', '--meta-len=0', '--use-magic', '--use-magic-len'], check=True)
        inventory = {path.relative_to(assets).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                     for path in sorted(assets.rglob('*')) if path.is_file()}
        (output / 'fixture.json').write_text(json.dumps(inventory, indent=2) + '\n', encoding='utf-8')
        print('Added the deterministic 262144-byte static backpressure fixture.')


if __name__ == '__main__':
    main()
