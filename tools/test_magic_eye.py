"""Build/run the portable renderer and the native NVS adapter on a host.

Usage: python tools/test_magic_eye.py [--cc gcc] [--sanitize] [--images DIR]
The optional images are synthetic levels 0/50/100, not device captures.
"""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--cc',default=os.environ.get('CC','gcc'))
parser.add_argument('--sanitize',action='store_true')
parser.add_argument('--images',type=Path)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
if args.images:
    args.images=args.images.resolve()
    args.images.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='yoradio-magic-eye-') as temporary:
    for port,adapter in [('esp32','idf/components/magic_eye/magic_eye_service.c')]:
        exe=Path(temporary)/(port+('.exe' if os.name=='nt' else ''))
        command=[args.cc,'-std=c11','-O1','-g','-Wall','-Wextra','-Wpedantic','-Werror',
                 '-Itests/fixtures/magic_eye','-Iidf/components/magic_eye',
                 '-IyoRadio/src/displays/tools','-Iesp8266/rtos-sdk-native/main',
                 'tests/magic_eye_host.c',adapter,'idf/components/magic_eye/magic_eye_core.c',
                 '-o',str(exe)]
        if args.sanitize:
            command+=['-fsanitize=undefined','-fsanitize-undefined-trap-on-error']
        subprocess.run(command,cwd=root,check=True)
        print(port,flush=True)
        subprocess.run([str(exe)]+([str(args.images)] if args.images else []),cwd=root,check=True)

    # The disabled interface must link without the renderer or NVS adapter.
    disabled=Path(temporary)/('disabled.exe' if os.name=='nt' else 'disabled')
    subprocess.run([args.cc,'-std=c11','-O2','-Wall','-Wextra','-Werror',
        '-DCONFIG_YORADIO_MAGIC_EYE=0','-Itests/fixtures/magic_eye',
        '-Iidf/components/magic_eye','-IyoRadio/src/displays/tools',
        'tests/magic_eye_disabled_host.c','-o',str(disabled)],cwd=root,check=True)
    subprocess.run([str(disabled)],check=True)
    print('PASS: build-disabled interface links without renderer/NVS objects')
