"""Record actual distributed native files, not a claim of license compliance.

Do not publish the binaries until every native component has been mapped to its
license, corresponding sources/build options and replacement instructions. This
report intentionally contains relative paths, never build/user paths.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def inventory(root):
    from adreplacer.payload import verify
    manifest,digest=verify(root)
    natives=[]
    for name,info in manifest['files'].items():
        path=Path(root)/name
        with path.open('rb') as stream:magic=stream.read(4)
        if magic[:2]!=b'MZ' and magic!=b'\x7fELF':continue
        dependencies=[]
        if magic==b'\x7fELF':
            raw=subprocess.check_output(['readelf','-d',str(path)],text=True)
            dependencies=re.findall(r'\(NEEDED\).*?\[(.*?)\]',raw)
        else:
            import pefile
            pe=pefile.PE(str(path),fast_load=True)
            try:
                pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
                dependencies=[entry.dll.decode('ascii') for entry in getattr(pe,'DIRECTORY_ENTRY_IMPORT',[])]
            finally:pe.close()
        natives.append({'path':name,**info,'dependencies':sorted(dependencies)})
    packages=sorted(({'name':d.metadata['Name'],'version':d.version} for d in importlib.metadata.distributions()),key=lambda d:d['name'].lower())
    return {'schema':1,'product':'Adreplacer','version':manifest['version'],
            'system':platform.system(),'architecture':platform.machine(),
            'python':platform.python_version(),'payload_sha256':digest,
            'native_files':natives,'build_packages':packages,
            'public_binary_approved':False,
            'pending':['Exact native-component licenses/notices and corresponding-source/build evidence',
                       'Shared-library replacement/rebuild verification',
                       'Target-device audio/permission acceptance',
                       'Eligible GitHub PR approval and required checks',
                       'Explicit unsigned prerelease support/signing decision']}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('payload',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args();args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(inventory(args.payload),indent=2)+'\n')
