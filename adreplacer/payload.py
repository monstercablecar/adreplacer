"""Verified directory installs. User state lives outside immutable release inputs.

No recursive uninstall: old versions remain available for recovery. Validation is
performed during installation, not launch, so users can replace LGPL libraries.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import tempfile

from .install import atomic_file, private_directory, reject_links

MANIFEST = 'payload-manifest.json'
PRODUCT = 'Adreplacer'
APP_OWNER = b'Adreplacer application releases v1'


def entries(root):
    root = Path(root).absolute()
    reject_links(root)
    result = {}
    for path in sorted(root.rglob('*')):
        reject_links(path)
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError('Unsupported payload entry')
        name = path.relative_to(root).as_posix()
        if name == MANIFEST:
            continue
        if name == '.adreplacer-owned' and path.read_bytes() == b'Adreplacer release v1':
            continue
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        result[name] = {'sha256': digest, 'bytes': path.stat().st_size,
                        'executable': bool(path.stat().st_mode & 0o111)}
    return result


def write_manifest(root, version, executable):
    root = Path(root)
    document = {'schema': 1, 'product': PRODUCT, 'version': version,
                'executable': executable, 'files': entries(root)}
    atomic_file(root / MANIFEST, json.dumps(document, sort_keys=True, indent=2).encode())
    verify(root)
    return document


def verify(root):
    root = Path(root)
    reject_links(root / MANIFEST)
    raw = (root / MANIFEST).read_bytes()
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError('Oversized payload manifest')
    document = json.loads(raw)
    if document.get('schema') != 1 or document.get('product') != PRODUCT:
        raise ValueError('Unrecognized application payload')
    executable = document.get('executable')
    if executable not in ('Adreplacer-Setup', 'Adreplacer-Setup.exe'):
        raise ValueError('Invalid payload executable')
    expected = document.get('files')
    if not isinstance(expected, dict) or executable not in expected:
        raise ValueError('Incomplete payload manifest')
    for name in expected:
        path = PurePosixPath(name)
        if (not name or path.is_absolute() or '..' in path.parts or
                '\\' in name or ':' in name or path.as_posix() != name):
            raise ValueError('Unsafe payload path')
    if entries(root) != expected:
        raise ValueError('Application payload failed size/hash/file verification')
    return document, hashlib.sha256(raw).hexdigest()


def installed_executable(data_dir):
    """Resolve the current owned release, including legacy single-file installs."""
    root = Path(data_dir).absolute()
    reject_links(root)
    root = root.resolve()
    marker = root / 'installation.json'
    reject_links(marker)
    document = json.loads(marker.read_text())
    if document.get('product') != PRODUCT or document.get('status') != 'installed':
        raise ValueError('No completed Adreplacer installation')
    executable = Path(document['executable']).absolute()
    reject_links(executable)
    executable = executable.resolve()
    if root / 'app' not in executable.parents or not executable.is_file():
        raise ValueError('Installed executable is outside the owned app directory')
    return executable


def install_payload(data_dir, source, resource_dir=None):
    """Stage/hash the entire payload before atomically selecting it as current.

    Callers hold app.lock. Nothing touches media, state or pairing; a failed copy
    or metadata promotion leaves the previous installation selected and runnable.
    """
    from .install import install_documentation
    source = Path(source).absolute()
    document, digest = verify(source)
    root = private_directory(data_dir)
    marker = root / 'installation.json'
    reject_links(marker)
    app = private_directory(root / 'app')
    ownership = app / '.adreplacer-owned'
    reject_links(ownership)
    if ownership.exists() and ownership.read_bytes() != APP_OWNER:
        raise ValueError('Unrecognized application directory ownership')
    if marker.exists():
        if json.loads(marker.read_text()).get('product') != PRODUCT:
            raise ValueError('Unrecognized installation metadata')
    elif any(app.iterdir()) and not ownership.is_file():
        raise ValueError('Existing app folder is not installer-owned')
    # Establish durable ownership before creating any release directory, so an
    # interrupted first installation can be retried without a current selection.
    atomic_file(ownership, APP_OWNER)
    releases = private_directory(app / 'releases')
    # Unique directory means interrupted versions and previous releases are never
    # overwritten or recursively removed, even if this version is installed twice.
    target = Path(tempfile.mkdtemp(prefix=digest[:12] + '-', dir=releases))
    atomic_file(target / '.adreplacer-owned', b'Adreplacer release v1')
    for name, info in document['files'].items():
        destination = target / name
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        reject_links(destination)
        with (source / name).open('rb') as stream:
            with destination.open('xb') as output:
                shutil.copyfileobj(stream, output)
        os.chmod(destination, 0o700 if info['executable'] else 0o600)
    # Verify the copied bytes before adding installer ownership metadata. Modes
    # are normalized to owner-only while preserving each executable bit.
    (target / '.adreplacer-owned').unlink()
    atomic_file(target / MANIFEST, (source / MANIFEST).read_bytes())
    verify(target)
    atomic_file(target / '.adreplacer-owned', b'Adreplacer release v1')
    executable = target / document['executable']
    install_documentation(root, resource_dir)
    atomic_file(marker, json.dumps({'product': PRODUCT, 'version': document['version'],
                'status': 'installed', 'executable': str(executable),
                'payload_sha256': digest}, indent=2).encode())
    return executable
