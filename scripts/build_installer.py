"""Build on the target OS with clean allowlisted release inputs, never personal state."""
from pathlib import Path
import hashlib
import platform
import zipfile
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

def archive_files(source, output):
    """Deterministic flat archive, including executable modes and no symlinks."""
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(Path(source).rglob('*')):
            if path.is_symlink():raise ValueError('Symlink in release payload')
            if not path.is_file():continue
            item=zipfile.ZipInfo(path.relative_to(source).as_posix(), (2026,1,1,0,0,0))
            item.compress_type=zipfile.ZIP_DEFLATED
            item.external_attr=(0o100755 if path.stat().st_mode&0o111 else 0o100644)<<16
            archive.writestr(item,path.read_bytes())
    return output


def dereference_internal_links(root):
    # PyInstaller uses aliases for some shared objects. Turn only in-payload file
    # aliases into regular files; external links/directories are release errors.
    root=Path(root).resolve()
    for path in sorted(root.rglob('*')):
        if not path.is_symlink():continue
        resolved=path.resolve(strict=True)
        if root not in resolved.parents or not resolved.is_file():
            raise ValueError('External or directory link in frozen application')
        data=resolved.read_bytes();mode=resolved.stat().st_mode
        path.unlink();path.write_bytes(data);path.chmod(mode&0o777)


def companion_archive(browser, output):
    """Shareable extension source must carry its own license and install limits."""
    if browser not in ('chromium','firefox'):raise ValueError('Unknown companion')
    with tempfile.TemporaryDirectory() as temporary:
        target=Path(temporary)
        stage_companions(ROOT/'browser',target)
        folder=target/browser
        shutil.copy2(ROOT/'LICENSE',folder/'LICENSE')
        (folder/'README.txt').write_text(
            'Adreplacer Companion - development package\n'
            'PolyForm Noncommercial 1.0.0; see LICENSE. No commercial-use grant.\n'
            'Install the desktop companion separately and pair this browser.\n'
            'Chrome/Brave/Edge: Extensions > Developer mode > Load unpacked.\n'
            'Chromium requests storage and the broad debugger permission for YouTube Skip.\n'
            'Firefox: about:debugging > This Firefox > Load Temporary Add-on > manifest.json.\n'
            'Firefox temporary installation expires at restart; storage permission only.\n'
            'Private windows need separate browser approval. No browser policy is changed.\n'
            'These generic files contain no private pairing seed. Never share installed copies.\n'
            'https://github.com/monstercablecar/adreplacer\n',encoding='utf-8')
        return archive_files(folder,output)


def main():
    sys.path.insert(0,str(ROOT))
    from scripts.package_source import source_files
    source_files()  # Reject unreviewed/symlinked/private inputs before freezing.
    subprocess.run([sys.executable,str(ROOT/'scripts/build_companions.py')],check=True)
    (ROOT/'build').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='release-',dir=ROOT/'build') as temp:
        stage=Path(temp);stage_companions(ROOT/'browser',stage)
        from collect_notices import collect
        collect(stage/'third_party_licenses')
        (stage/'docs').mkdir()
        for name in ('ARCHITECTURE.md','AGENT-HANDOFF.md','MANUAL-TESTING.md','RELEASE-CHECKLIST.md','SITE-SUPPORT.md','INSTALLER.md','BUILDING.md','DOWNLOAD-RELEASE.md','SOURCING.md','PREPARATION-AUDIT.md','VALIDATION.md'):
            shutil.copy2(ROOT/'docs'/name,stage/'docs'/name)
        command=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--windowed','--name','Adreplacer-Setup',
                 '--distpath',str(ROOT/'dist/payload'),'--workpath',str(ROOT/'build/installer'),'--specpath',str(ROOT/'build'),
                 '--add-data',str(stage/'chromium')+':browser/chromium','--add-data',str(stage/'firefox')+':browser/firefox',
                 '--add-data',str(ROOT/'catalog/hubble.json')+':catalog','--add-data',str(ROOT/'LICENSE')+':.','--add-data',str(ROOT/'THIRD_PARTY_NOTICES.md')+':.',
                 '--add-data',str(stage/'third_party_licenses')+':third_party_licenses',
                 '--add-data',str(stage/'docs')+':docs','--add-data',str(ROOT/'AGENTS.md')+':.',
                 '--add-data',str(ROOT/'CONTRIBUTING.md')+':.','--add-data',str(ROOT/'SECURITY.md')+':.',
                 '--exclude-module','PySide6.QtWebEngineCore','--exclude-module','PySide6.QtWebEngineWidgets',str(ROOT/'adreplacer_launcher.py')]
        subprocess.run(command,check=True,cwd=ROOT)
    from adreplacer.payload import write_manifest
    from adreplacer.install import VERSION
    payload=ROOT/'dist/payload/Adreplacer-Setup'
    executable='Adreplacer-Setup.exe' if sys.platform=='win32' else 'Adreplacer-Setup'
    dereference_internal_links(payload)
    write_manifest(payload,VERSION,executable)
    release=ROOT/'dist/release';release.mkdir(parents=True,exist_ok=True)
    label=f'Adreplacer-{VERSION}-{platform.system().lower()}-{platform.machine().lower()}'
    payload_zip=archive_files(payload,release/(label+'-payload.zip'))
    products=[payload_zip]
    for browser in ('chromium','firefox'):
        products.append(companion_archive(browser,release/f'Adreplacer-Companion-{VERSION}-{browser}-unpacked.zip'))
    with tempfile.TemporaryDirectory(dir=ROOT/'build') as temporary:
        stage=Path(temporary)
        config={'sha256':hashlib.sha256(payload_zip.read_bytes()).hexdigest(),'executable':executable}
        (stage/'bootstrap.json').write_text(json.dumps(config))
        shutil.copy2(payload_zip,stage/'payload.zip')
        name=label+'-Setup'
        subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed',
                        '--name',name,'--distpath',str(release),'--workpath',str(ROOT/'build/bootstrap'),
                        '--specpath',str(ROOT/'build'),'--add-data',str(stage/'payload.zip')+':.',
                        '--add-data',str(stage/'bootstrap.json')+':.',
                        str(ROOT/'scripts/installer_bootstrap.py')],check=True,cwd=ROOT)
        products.append(release/(name+('.exe' if sys.platform=='win32' else '')))
    lines=[]
    for product in products:
        with product.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
        lines.append(digest+'  '+product.name+'\n')
    (release/'SHA256SUMS').write_text(''.join(lines))
    print('Built candidate artifacts in',release,'without media, state or pairing credentials.')
    print('NOT publication approval: native-license evidence and platform acceptance remain separate gates.')
if __name__=='__main__':main()
