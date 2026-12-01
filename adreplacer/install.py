"""Per-user installation and verified offline media. No browser policy changes."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import subprocess
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

VERSION='0.6.1'
COMPANION_FILES=('background.js','input.js','content.js','sites.js','overlay.html','overlay.js','overlay.css','options.html','options.js','options.css','manifest.json')

def resources():
    if getattr(sys,'_MEIPASS',None):return Path(sys._MEIPASS)
    package=Path(__file__).resolve().parent
    if (package/'_resources').is_dir():return package/'_resources'
    return package.parent

def user_data_dir():
    if sys.platform=='win32':return Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'Adreplacer'
    return Path.home()/'.local/share/adreplacer'

def runtime_data_dir():
    return user_data_dir() if getattr(sys,'frozen',False) or (Path(__file__).parent/'_resources').is_dir() else resources()/'.local'

def reject_links(path):
    path=Path(path).absolute()
    for part in (path,*path.parents):
        if part.is_symlink():raise ValueError(f'Symlink destination is not allowed: {part}')
        if part.exists() and getattr(part.lstat(),'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0):
            raise ValueError('Windows reparse-point destination is not allowed')

def private_directory(path):
    path=Path(path).absolute();reject_links(path)
    if path.exists() and not path.is_dir():raise ValueError('Destination is not a directory')
    if path.exists() and hasattr(os,'getuid') and path.stat().st_uid!=os.getuid():raise ValueError('Destination is owned by another user')
    path.mkdir(parents=True,exist_ok=True,mode=0o700)
    if os.name!='nt':path.chmod(0o700)
    return path

def atomic_file(path,data,mode=0o600):
    path=Path(path);reject_links(path)
    fd,name=tempfile.mkstemp(prefix='.adreplacer-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        os.chmod(name,mode);os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)

def catalog():return json.loads((resources()/'catalog/hubble.json').read_text())

def verify_media(directory,progress=lambda *_:None):
    directory=Path(directory);found=[]
    for index,item in enumerate(catalog()):
        name=item['file']
        if Path(name).name!=name:raise ValueError('Unsafe catalog filename')
        path=directory/name
        progress(f'Checking local film {index+1}/40: {item["title"]}',index)
        if not path.is_file() or path.is_symlink():continue
        if path.stat().st_size!=item['bytes']:continue
        with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        if digest==item['sha256']:found.append({**item,'path':str(path.resolve())})
    return found

class OfficialRedirects(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        validate_source(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def validate_source(url):
    u=urlsplit(url)
    if u.scheme!='https' or u.hostname!='cdn.esahubble.org' or u.port not in (None,443):raise ValueError('Unapproved documentary source')

def download_media(directory,progress=lambda *_:None):
    directory=private_directory(directory);known={f['file'] for f in verify_media(directory)}
    opener=build_opener(OfficialRedirects())
    for i,item in enumerate(catalog()):
        if item['file'] in known:continue
        validate_source(item['download'])
        path=directory/item['file'];reject_links(path)
        progress(f'Downloading film {i+1}/40: {item["title"]}',i)
        fd,name=tempfile.mkstemp(prefix='.film-',suffix='.part',dir=directory)
        try:
            size=0;digest=hashlib.sha256();started=time.monotonic()
            with os.fdopen(fd,'wb') as output,opener.open(Request(item['download'],headers={'User-Agent':'Adreplacer/0.3'}),timeout=30) as response:
                while chunk:=response.read(256*1024):
                    size+=len(chunk)
                    if size>item['bytes'] or time.monotonic()-started>600:raise ValueError('Download size/time limit exceeded')
                    output.write(chunk);digest.update(chunk)
            if size!=item['bytes'] or digest.hexdigest()!=item['sha256']:raise ValueError('Film verification failed; incomplete file was not registered')
            os.replace(name,path)
        finally:Path(name).unlink(missing_ok=True)
    return verify_media(directory,progress)

def register_media(data_dir,films):
    from .core import Library
    lib=Library(data_dir)
    for film in films:
        if not Path(film['path']).is_file():raise ValueError('Downloaded file is missing')
        if not any(f['path']==film['path'] for f in lib.data['films']):
            lib.data['films'].append(dict(path=film['path'],title=film['title'],credit=film['credit'],source=film['source'],license=film['license'],position=0,completed=False))
    lib.save()

def prepare_companions(data_dir,token,source=None):
    # POSIX owner-only directories are enforced. Windows keeps manual pairing until ACL handling is device-tested.
    target=private_directory(Path(data_dir)/'companions');source=Path(source or resources()/'browser')
    for browser in ('chromium','firefox'):
        dest=private_directory(target/browser)
        marker=dest/'.adreplacer-owned'
        if any(dest.iterdir()) and not marker.is_file():raise ValueError('Refusing to modify an unrecognized companion directory')
        atomic_file(marker,b'Adreplacer companion v1')
        for filename in COMPANION_FILES:
            atomic_file(dest/filename,(source/browser/filename).read_bytes())
        if os.name!='nt':atomic_file(dest/'local-pairing.json',json.dumps({'token':token}).encode())
    return target

def install_executable(data_dir,source_executable,resource_dir=None):
    # New release builds use a replaceable shared-library directory. Legacy local
    # onefile builds retain their upgrade path; never copy only an onedir launcher.
    from .payload import MANIFEST, install_payload
    payload=Path(source_executable).absolute().parent
    # PyInstaller onedir stores its runtime beside the launcher. Loss of the
    # manifest must never select the legacy single-file copy path.
    if (payload/'_internal').is_dir() and not (payload/MANIFEST).is_file():
        raise ValueError('Directory application payload is missing its required manifest')
    if (payload/MANIFEST).exists():
        return install_payload(data_dir,payload,resource_dir)
    data_dir=private_directory(data_dir);marker=data_dir/'installation.json'
    if marker.exists():
        reject_links(marker)
        if json.loads(marker.read_text()).get('product')!='Adreplacer':raise ValueError('Unrecognized installation metadata')
    root=private_directory(data_dir/'app')
    if any(root.iterdir()) and not marker.exists():raise ValueError('Existing app folder is not owned by this installer')
    executable=root/('Adreplacer.exe' if os.name=='nt' else 'Adreplacer')
    # Establish durable ownership before any file promotion, so interrupted setup is retryable.
    atomic_file(marker,json.dumps({'product':'Adreplacer','version':VERSION,'status':'installing','executable':str(executable)}).encode())
    source_executable=Path(source_executable).resolve()
    # Never replace arbitrary directories or copy into a running source executable.
    if executable.resolve()!=source_executable:
        reject_links(executable)
        fd,tmp=tempfile.mkstemp(prefix='.app-',dir=root)
        try:
            with os.fdopen(fd,'wb') as out,source_executable.open('rb') as src:shutil.copyfileobj(src,out)
            os.chmod(tmp,0o700);os.replace(tmp,executable)
        finally:Path(tmp).unlink(missing_ok=True)
    install_documentation(data_dir,resource_dir)
    atomic_file(marker,json.dumps({'product':'Adreplacer','version':VERSION,'status':'installed','executable':str(executable)}).encode())
    return executable

DOCUMENTATION=('ARCHITECTURE.md','AGENT-HANDOFF.md','MANUAL-TESTING.md','RELEASE-CHECKLIST.md','SITE-SUPPORT.md','INSTALLER.md','BUILDING.md','DOWNLOAD-RELEASE.md','SOURCING.md','PREPARATION-AUDIT.md','VALIDATION.md')

def install_documentation(data_dir,source=None):
    """Expose bundled handoff notes beside the installed executable, never user data."""
    source=Path(source or resources())
    target=private_directory(Path(data_dir)/'documentation')
    marker=target/'.adreplacer-owned'
    if any(target.iterdir()) and not marker.is_file():
        raise ValueError('Existing documentation folder is not installer-owned')
    atomic_file(marker,b'Adreplacer documentation v1')
    for name in DOCUMENTATION:
        path=source/'docs'/name
        if path.is_file():atomic_file(target/name,path.read_bytes())
    for name in ('AGENTS.md','LICENSE','THIRD_PARTY_NOTICES.md','CONTRIBUTING.md','SECURITY.md'):
        path=source/name
        if path.is_file():atomic_file(target/name,path.read_bytes())
    return target

def write_launcher(executable,data_dir,launcher_dir=None,background=False):
    mode=' --run --data-dir '  # Legacy background argument never creates a hidden instance.
    if os.name=='nt':
        directory=Path(launcher_dir or Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs')
        directory.mkdir(parents=True,exist_ok=True);reject_links(directory)
        path=directory/'Adreplacer.cmd'
        if path.exists() and 'Adreplacer-owned' not in path.read_text():raise ValueError('Existing launcher is not installer-owned')
        quote=lambda value:'"'+str(value).replace('%','%%')+'"'
        text='@echo off\nrem Adreplacer-owned\nsetlocal DisableDelayedExpansion\nstart "" '+quote(executable)+mode+quote(data_dir)+'\n'
    else:
        directory=Path(launcher_dir or Path.home()/'.local/share/applications');directory.mkdir(parents=True,exist_ok=True);reject_links(directory)
        path=directory/'adreplacer.desktop'
        if path.exists() and 'X-Adreplacer-Owned=true' not in path.read_text():raise ValueError('Existing launcher is not installer-owned')
        def quote(value):
            value=str(value)
            if '\n' in value or '\r' in value:raise ValueError('Invalid launcher path')
            return '"'+value.replace('\\','\\\\').replace('"','\\"').replace('`','\\`').replace('$','\\$').replace('%','%%')+'"'
        text='[Desktop Entry]\nType=Application\nName=Adreplacer\nComment=Offline documentary ad replacement\nIcon=video-x-generic\nTerminal=false\nX-Adreplacer-Owned=true\nExec='+quote(executable)+mode+quote(data_dir)+'\n'
    atomic_file(path,text.encode(),0o700)
    return path


def desktop_directory():
    if os.name=='nt':
        import ctypes
        buffer=ctypes.create_unicode_buffer(32768)
        result=ctypes.windll.shell32.SHGetFolderPathW(None,0x10,None,0,buffer)
        if result!=0:raise OSError('Could not find the Desktop folder')
        return Path(buffer.value)
    try:
        result=subprocess.run(['xdg-user-dir','DESKTOP'],check=True,capture_output=True,text=True,timeout=3)
        path=Path(result.stdout.strip())
        if path.is_absolute() and path!=Path.home():return path
    except (OSError,subprocess.SubprocessError):pass
    return Path.home()/'Desktop'

def write_desktop_shortcut(executable,data_dir,directory=None):
    return write_launcher(executable,data_dir,directory or desktop_directory(),background=False)


def write_test_shortcut(executable, directory=None):
    """A separate manual-test launcher, containing only fixed public destinations."""
    directory=Path(directory or desktop_directory());directory.mkdir(parents=True,exist_ok=True);reject_links(directory)
    if os.name=='nt':
        path=directory/'Adreplacer Test.cmd'
        marker='rem Adreplacer-owned'
        value=str(executable)
        if any(c in value for c in ('\n','\r','"')):raise ValueError('Invalid launcher path')
        text='@echo off\n'+marker+'\nsetlocal DisableDelayedExpansion\nstart "" "'+value.replace('%','%%')+'" --test-services --browser brave\n'
    else:
        path=directory/'adreplacer-test.desktop';marker='X-Adreplacer-Owned=true'
        value=str(executable)
        if '\n' in value or '\r' in value:raise ValueError('Invalid launcher path')
        value=value.replace('\\','\\\\').replace('"','\\"').replace('`','\\`').replace('$','\\$').replace('%','%%')
        text='[Desktop Entry]\nType=Application\nName=Adreplacer Test\nComment=Open streaming services in Brave for manual testing\nIcon=video-x-generic\nTerminal=false\n'+marker+'\nExec="'+value+'" --test-services --browser brave\n'
    if path.exists() and marker not in path.read_text():raise ValueError('Existing test launcher is not installer-owned')
    atomic_file(path,text.encode(),0o700)
    return path
