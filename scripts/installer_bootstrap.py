"""Thin self-extractor: no network, browser policy, elevation, or Qt imports.

The build injects a fixed payload ZIP and SHA-256. Its child setup installs the
complete application folder. Keep extraction alive until that setup window exits.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile
import zipfile


def extract(archive, target, expected_sha256):
    archive, target = Path(archive), Path(target)
    with archive.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != expected_sha256:
            raise ValueError('Installer payload checksum mismatch')
    with zipfile.ZipFile(archive) as source:
        infos = source.infolist()
        if len(infos) > 20000 or sum(i.file_size for i in infos) > 2 * 1024**3:
            raise ValueError('Oversized installer payload')
        seen = set()
        reserved = {'con', 'prn', 'aux', 'nul', *(f'com{i}' for i in range(1,10)), *(f'lpt{i}' for i in range(1,10))}
        for info in infos:
            path = PurePosixPath(info.filename)
            # Case-fold for Windows collisions too. Explicit files only; each
            # ancestor is created below in a fresh, private temporary directory.
            key = info.filename.casefold()
            mode = info.external_attr >> 16
            if (info.orig_filename != info.filename or not info.filename or path.is_absolute() or '..' in path.parts or
                    path.as_posix() != info.filename or '\\' in info.filename or
                    ':' in info.filename or key in seen or info.is_dir() or
                    stat.S_IFMT(mode) not in (0, stat.S_IFREG) or
                    any(part.endswith(('.', ' ')) or part.split('.')[0].casefold() in reserved for part in path.parts)):
                raise ValueError('Unsafe installer archive entry')
            seen.add(key)
        if any('/'.join(name.split('/')[:i]) in seen for name in seen for i in range(1,len(name.split('/')))):
            raise ValueError('File/directory collision in installer archive')
        for info in infos:
            destination = target / info.filename
            destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with source.open(info) as stream, destination.open('xb') as output:
                import shutil
                shutil.copyfileobj(stream, output)
            os.chmod(destination, 0o700 if info.external_attr >> 16 & 0o111 else 0o600)
    return target


def main():
    resources = Path(sys._MEIPASS)
    try:
        config = json.loads((resources / 'bootstrap.json').read_text())
        with tempfile.TemporaryDirectory(prefix='adreplacer-setup-') as temporary:
            target = extract(resources / 'payload.zip', temporary, config['sha256'])
            executable = config['executable']
            if executable not in ('Adreplacer-Setup', 'Adreplacer-Setup.exe'):
                raise ValueError('Invalid installer entry point')
            env={**os.environ,'PYINSTALLER_RESET_ENVIRONMENT':'1'}
            result = subprocess.run([str(target / executable), '--setup', *sys.argv[1:]], cwd=target,env=env)
            return result.returncode
    except Exception as error:
        text = 'Adreplacer setup could not start: ' + str(error)
        if sys.stderr:print(text,file=sys.stderr,flush=True)
        if '--smoke-test' in sys.argv:return 1
        if sys.platform == 'win32':
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text, 'Adreplacer setup', 0x10)
        else:
            # GUI failure where available, stderr otherwise. No shell interpolation.
            import shutil
            if shutil.which('zenity'):
                subprocess.run(['zenity', '--error', '--text', text], check=False)
        return 1


if __name__ == '__main__':
    sys.exit(main())
