"""Build on the target OS with clean allowlisted release inputs, never personal state."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
FILES=('background.js','input.js','content.js','sites.js','overlay.html','overlay.js','overlay.css','options.html','options.js','options.css','manifest.json')

def stage_companions(source,target):
    for browser in ('chromium','firefox'):
        src=source/browser;dest=target/browser;dest.mkdir(parents=True)
        if (src/'local-pairing.json').exists():raise RuntimeError('Refusing to stage credentials')
        m=json.loads((src/'manifest.json').read_text())
        if browser=='chromium':
            assert m['background']=={'service_worker':'background.js'}
        else:
            assert m['background']=={'scripts':['sites.js','input.js','background.js']}
            assert m['browser_specific_settings']['gecko']['id']=='adreplacer@local.invalid'
        for filename in FILES:shutil.copy2(src/filename,dest/filename)

def main():
    subprocess.run([sys.executable,str(ROOT/'scripts/build_companions.py')],check=True)
    (ROOT/'build').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='release-',dir=ROOT/'build') as temp:
        stage=Path(temp);stage_companions(ROOT/'browser',stage)
        from collect_notices import collect
        collect(stage/'third_party_licenses')
        (stage/'docs').mkdir()
        for name in ('ARCHITECTURE.md','AGENT-HANDOFF.md','MANUAL-TESTING.md','RELEASE-CHECKLIST.md','SITE-SUPPORT.md','INSTALLER.md','BUILDING.md','SOURCING.md','PREPARATION-AUDIT.md','VALIDATION.md'):
            shutil.copy2(ROOT/'docs'/name,stage/'docs'/name)
        command=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed','--name','Adreplacer-Setup',
                 '--distpath',str(ROOT/'dist'),'--workpath',str(ROOT/'build/installer'),'--specpath',str(ROOT/'build'),
                 '--add-data',str(stage/'chromium')+':browser/chromium','--add-data',str(stage/'firefox')+':browser/firefox',
                 '--add-data',str(ROOT/'catalog/hubble.json')+':catalog','--add-data',str(ROOT/'LICENSE')+':.','--add-data',str(ROOT/'THIRD_PARTY_NOTICES.md')+':.',
                 '--add-data',str(stage/'third_party_licenses')+':third_party_licenses',
                 '--add-data',str(stage/'docs')+':docs','--add-data',str(ROOT/'AGENTS.md')+':.',
                 '--add-data',str(ROOT/'CONTRIBUTING.md')+':.','--add-data',str(ROOT/'SECURITY.md')+':.',
                 '--exclude-module','PySide6.QtWebEngineCore','--exclude-module','PySide6.QtWebEngineWidgets',str(ROOT/'adreplacer_launcher.py')]
        subprocess.run(command,check=True,cwd=ROOT)
    binary=ROOT/'dist'/('Adreplacer-Setup.exe' if sys.platform=='win32' else 'Adreplacer-Setup')
    with binary.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    (ROOT/'dist/SHA256SUMS').write_text(digest+'  '+binary.name+'\n')
    print('Built',binary,'with no media, local state or pairing credentials.')
if __name__=='__main__':main()
