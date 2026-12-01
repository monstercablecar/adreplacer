"""CI package acceptance using disposable paths; no sign-in or audio mutation."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('payload',type=Path)
    parser.add_argument('--setup-executable',type=Path,required=True)
    args=parser.parse_args()
    from adreplacer.install import install_executable,prepare_companions,write_launcher,write_desktop_shortcut,write_test_shortcut
    from adreplacer.payload import verify,installed_executable
    payload=args.payload.resolve()
    manifest,_=verify(payload)
    with tempfile.TemporaryDirectory(prefix='adreplacer smoke ü ') as temporary:
        root=Path(temporary);data=root/'private data';resources=payload/'_internal'
        (data).mkdir();(data/'state.json').write_text('{"preserved":true}')
        first=install_executable(data,payload/manifest['executable'],resources)
        second=install_executable(data,payload/manifest['executable'],resources)
        # Hosted Windows TEMP can use an 8.3 alias. The resolver returns the
        # canonical long path; compare file identity rather than path spelling.
        assert first.is_file()
        assert installed_executable(data).samefile(second)
        assert json.loads((data/'state.json').read_text())=={'preserved':True}
        prepare_companions(data,'disposable-test-token',resources/'browser')
        for browser in ('chromium','firefox'):
            folder=data/'companions'/browser
            assert (folder/'manifest.json').is_file()
            assert (folder/'local-pairing.json').exists()==(os.name!='nt')
        write_launcher(second,data,root/'menu')
        write_desktop_shortcut(second,data,root/'desktop')
        write_test_shortcut(second,root/'desktop')
        # Empty, separate library: this does not open the user's bridge or media.
        env={**os.environ,'QT_QPA_PLATFORM':'offscreen'}
        subprocess.run([str(args.setup_executable.resolve()),'--smoke-test','--data-dir',str(root/'thin setup')],check=True,env=env,timeout=90)
        subprocess.run([str(second),'--run','--smoke-test','--data-dir',str(root/'runtime')],check=True,env=env,timeout=45)
        subprocess.run([str(second),'--setup','--smoke-test','--data-dir',str(data)],check=True,env=env,timeout=45)
        assert (second.parent/'_internal/catalog/hubble.json').is_file()
        assert (data/'documentation/LICENSE').is_file()
    print('Packaged install, upgrade, companions, shortcuts and Qt launch smoke passed; real audio and browser acceptance remain separate.')


if __name__=='__main__':main()
