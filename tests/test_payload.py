"""Install failure, rollback and hostile archive cases; never mutate real audio."""
import hashlib
import json
from pathlib import Path
import stat
import zipfile

import pytest

from adreplacer.payload import install_payload, installed_executable, verify, write_manifest
from scripts.installer_bootstrap import extract


@pytest.fixture
def payload(tmp_path):
    root = tmp_path / 'payload'; root.mkdir()
    exe = root / 'Adreplacer-Setup'; exe.write_bytes(b'launcher'); exe.chmod(0o700)
    (root / '_internal').mkdir()
    (root / '_internal/library.so').write_bytes(b'library bytes')
    write_manifest(root, 'test', exe.name)
    return root


def test_complete_install_preserves_state_and_previous_version(payload, tmp_path):
    root = tmp_path / 'space and ü install'; root.mkdir()
    (root / 'state.json').write_text('library/progress')
    (root / 'bridge-token').write_text('existing pairing')
    first = install_payload(root, payload)
    second = install_payload(root, payload)
    assert first != second and first.read_bytes() == second.read_bytes() == b'launcher'
    assert installed_executable(root) == second
    assert (second.parent / '_internal/library.so').read_bytes() == b'library bytes'
    assert (root / 'state.json').read_text() == 'library/progress'
    assert (root / 'bridge-token').read_text() == 'existing pairing'
    assert verify(second.parent)[0]['version'] == 'test'


def test_interruption_keeps_previous_selection(payload, tmp_path, monkeypatch):
    import adreplacer.payload as module
    root = tmp_path / 'install'; first = install_payload(root, payload)
    before = (root / 'installation.json').read_bytes()
    original = module.atomic_file
    def fail(path, data, *args):
        if Path(path).name == 'installation.json': raise OSError('disk full')
        return original(path, data, *args)
    monkeypatch.setattr(module, 'atomic_file', fail)
    with pytest.raises(OSError): install_payload(root, payload)
    assert (root / 'installation.json').read_bytes() == before
    assert installed_executable(root) == first and first.is_file()


def test_interrupted_first_install_can_be_retried(payload, tmp_path, monkeypatch):
    import adreplacer.payload as module
    root=tmp_path/'first install';original=module.atomic_file
    def fail(path,data,*args):
        if Path(path).name=='installation.json':raise OSError('interrupted')
        return original(path,data,*args)
    monkeypatch.setattr(module,'atomic_file',fail)
    with pytest.raises(OSError):install_payload(root,payload)
    assert not (root/'installation.json').exists()
    monkeypatch.setattr(module,'atomic_file',original)
    assert install_payload(root,payload)==installed_executable(root)


@pytest.mark.parametrize('defect', ['changed', 'missing', 'extra', 'symlink'])
def test_invalid_payload_never_changes_current(payload, tmp_path, defect):
    root = tmp_path / 'install'; first = install_payload(root, payload)
    lib = payload / '_internal/library.so'
    if defect == 'changed': lib.write_bytes(b'tampered')
    if defect == 'missing': lib.unlink()
    if defect == 'extra': (payload / 'local-pairing.json').write_text('private')
    if defect == 'symlink':
        lib.unlink(); lib.symlink_to(first)
    with pytest.raises(ValueError): install_payload(root, payload)
    assert installed_executable(root) == first


def test_unowned_install_and_outside_current_rejected(payload, tmp_path):
    root = tmp_path / 'install'; (root / 'app').mkdir(parents=True)
    (root / 'app/personal').write_text('keep')
    with pytest.raises(ValueError): install_payload(root, payload)
    assert (root / 'app/personal').read_text() == 'keep'
    (root / 'installation.json').write_text(json.dumps(dict(product='Adreplacer', status='installed', executable=str(payload / 'Adreplacer-Setup'))))
    with pytest.raises(ValueError): installed_executable(root)


def test_metadata_traversal_rejected(payload,tmp_path):
    root=tmp_path/'install';install_payload(root,payload)
    outside=tmp_path/'outside';outside.write_text('outside executable')
    metadata=json.loads((root/'installation.json').read_text())
    metadata['executable']=str(root/'app'/'..'/'..'/'outside')
    (root/'installation.json').write_text(json.dumps(metadata))
    with pytest.raises(ValueError):installed_executable(root)


def test_missing_manifest_cannot_fall_back_to_legacy_copy(payload,tmp_path):
    from adreplacer.install import install_executable
    root=tmp_path/'install';first=install_payload(root,payload)
    before=(root/'installation.json').read_bytes()
    (payload/'payload-manifest.json').unlink()
    with pytest.raises(ValueError):install_executable(root,payload/'Adreplacer-Setup')
    assert (root/'installation.json').read_bytes()==before
    assert installed_executable(root)==first


def test_thin_archive_roundtrip_and_checksum(payload, tmp_path):
    from scripts.build_installer import archive_files
    archive = archive_files(payload, tmp_path / 'payload.zip')
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    dest = tmp_path / 'extracted'; dest.mkdir()
    extract(archive, dest, digest)
    verify(dest)
    with pytest.raises(ValueError): extract(archive, dest, '0' * 64)


def test_companion_downloads_include_license_and_approval_limits(tmp_path):
    from scripts.build_installer import companion_archive,ROOT
    from adreplacer.install import COMPANION_FILES
    for browser in ('chromium','firefox'):
        archive=companion_archive(browser,tmp_path/(browser+'.zip'))
        with zipfile.ZipFile(archive) as package:
            assert set(package.namelist())==set(COMPANION_FILES)|{'LICENSE','README.txt'}
            assert package.read('LICENSE')==(ROOT/'LICENSE').read_bytes()
            assert b'debugger permission' in package.read('README.txt')
            assert b'expires at restart' in package.read('README.txt')


@pytest.mark.parametrize('names, mode', [(['../escape'], 0), (['/absolute'], 0),
    (['C:/escape'], 0), (['back\\slash'], 0), (['trailing.'], 0), (['nul\x00hidden'],0),
    (['same', 'SAME'], 0), (['a','a/b'],0), (['CON.txt'],0),
    (['link'], stat.S_IFLNK | 0o777)])
def test_hostile_archives_rejected_before_any_write(tmp_path, names, mode):
    archive = tmp_path / 'payload.zip'
    with zipfile.ZipFile(archive, 'w') as output:
        for name in names:
            item = zipfile.ZipInfo(name); item.filename=name; item.external_attr = mode << 16
            output.writestr(item, b'bad')
    dest = tmp_path / 'target'; dest.mkdir()
    with pytest.raises(ValueError): extract(archive, dest, hashlib.sha256(archive.read_bytes()).hexdigest())
    assert not list(dest.iterdir())
