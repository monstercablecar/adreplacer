"""Create a deterministic, allowlisted source archive; never includes installed data."""
from pathlib import Path
import hashlib
import re
import zipfile
ROOT=Path(__file__).resolve().parents[1]
FILES={'SOURCE_MANIFEST.txt','AGENTS.md','setup.py','MANIFEST.in','.gitignore','LICENSE','README.md','pyproject.toml','adreplacer_launcher.py',
       'CONTRIBUTING.md','SECURITY.md','THIRD_PARTY_NOTICES.md',
       'start-linux.sh','start-windows.bat','start-background-linux.sh','start-background-windows.bat'}
TREES={'.github','adreplacer','browser','catalog','docs','scripts','tests'}
EXTENSIONS={'.py','.js','.cjs','.html','.css','.json','.md','.yml','.yaml','.txt'}
DENIED={'state.json','bridge-token','bridge-origins.json','local-pairing.json'}
SECRET=re.compile(rb'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----)')

def source_files(root=ROOT):
    result=[]
    manifest=root/'SOURCE_MANIFEST.txt'
    if manifest.is_symlink():raise ValueError('Symlink source manifest')
    approved=set(manifest.read_text().splitlines())
    for name in approved:
        parts=Path(name).parts
        if not parts or Path(name).is_absolute() or '..' in parts or '\\' in name:
            raise ValueError('Invalid source manifest path')
    candidates=[root/name for name in FILES if (root/name).exists()]
    for name in TREES:
        if (root/name).exists():candidates.extend((root/name).rglob('*'))
    for path in sorted(candidates):
        rel=path.relative_to(root)
        if rel.parts[0] not in TREES and str(rel) not in FILES:continue
        if any(p in {'__pycache__','.pytest_cache','node_modules'} for p in rel.parts):continue
        if path.is_symlink():raise ValueError(f'Symlink in source: {rel}')
        if not path.is_file():continue
        if path.name=='BUILD-ENVIRONMENT.json':continue
        if rel.as_posix() not in approved:raise ValueError(f'Unreviewed source file: {rel}')
        if path.name in DENIED:raise ValueError(f'Private/generated file in source tree: {rel}')
        if str(rel) not in FILES and path.suffix not in EXTENSIONS:raise ValueError(f'Unexpected source file: {rel}')
        data=path.read_bytes()
        if SECRET.search(data):raise ValueError(f'Possible credential in {rel}')
        if len(data)>2*1024*1024:raise ValueError(f'Oversized source file: {rel}')
        result.append((str(rel).replace('\\','/'),data))
    missing=approved-{name for name,_ in result}
    if missing:raise ValueError(f'Missing approved source files: {sorted(missing)}')
    if not any(name=='LICENSE' for name,_ in result):raise ValueError('Missing source license')
    return result

def package(root=ROOT,output=None):
    output=Path(output or root/'dist/Adreplacer-source.zip');output.parent.mkdir(parents=True,exist_ok=True)
    files=source_files(root)
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,data in files:
            item=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED
            item.external_attr=(0o100755 if name.endswith('.sh') else 0o100644)<<16
            archive.writestr(item,data)
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix('.zip.sha256').write_text(f'{digest}  {output.name}\n')
    print(f'Source export: {len(files)} files; {output.name}; SHA256 {digest}')
    return output

if __name__=='__main__':package()
