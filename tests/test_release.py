"""Source-export failures must never leak private installed data."""
import zipfile
import pytest
from scripts.package_source import package,source_files

@pytest.fixture
def source(tmp_path):
    (tmp_path/'LICENSE').write_text('MIT')
    (tmp_path/'SOURCE_MANIFEST.txt').write_text('LICENSE\nSOURCE_MANIFEST.txt\ndocs/notes.md\n')
    (tmp_path/'docs').mkdir()
    (tmp_path/'docs/notes.md').write_text('Public notes')
    return tmp_path

def test_export_deterministic_and_excludes_runtime(source):
    (source/'media').mkdir();(source/'media/film.mp4').write_bytes(b'private media')
    (source/'.local').mkdir();(source/'.local/bridge-token').write_text('secret')
    (source/'docs/BUILD-ENVIRONMENT.json').write_text('private paths')
    a=package(source,source/'one.zip');b=package(source,source/'two.zip')
    assert a.read_bytes()==b.read_bytes()
    with zipfile.ZipFile(a) as z:assert set(z.namelist())=={'LICENSE','SOURCE_MANIFEST.txt','docs/notes.md'}

@pytest.mark.parametrize('name',['state.json','local-pairing.json','bridge-token','bridge-origins.json','film.mp4','cookies.json','private-settings.json','credentials.txt'])
def test_rejects_private_or_unexpected_files(source,name):
    (source/'docs'/name).write_text('private')
    with pytest.raises(ValueError):source_files(source)

def test_rejects_symlink(source):
    (source/'docs/link.md').symlink_to(source/'LICENSE')
    with pytest.raises(ValueError):source_files(source)

def test_rejects_credential(source):
    (source/'docs/secret.md').write_text('ghp_'+'a'*40)
    with pytest.raises(ValueError):source_files(source)


def test_nested_installed_companion_is_rejected(source):
    nested=source/'browser/installed/chromium';nested.mkdir(parents=True)
    (nested/'manifest.json').write_text('{}')
    with pytest.raises(ValueError):source_files(source)


def test_incremental_wheel_resources_are_cleaned(tmp_path):
    import subprocess
    import sys
    from pathlib import Path
    from scripts.package_source import ROOT
    for name,data in source_files(ROOT):
        target=tmp_path/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    resources=tmp_path/'output/adreplacer/_resources'
    stale=resources/'browser/chromium/local-pairing.json'
    stale.parent.mkdir(parents=True);stale.write_text('private stale seed')
    subprocess.run([sys.executable,'setup.py','build_py','--build-lib','output'],cwd=tmp_path,check=True,capture_output=True)
    assert not stale.exists()
    assert (resources/'catalog/hubble.json').is_file()
    from adreplacer.install import COMPANION_FILES,DOCUMENTATION
    expected={'catalog/hubble.json','LICENSE','THIRD_PARTY_NOTICES.md','AGENTS.md','CONTRIBUTING.md','SECURITY.md'}
    expected.update('docs/'+name for name in DOCUMENTATION)
    expected.update('browser/'+browser+'/'+name for browser in ('chromium','firefox') for name in COMPANION_FILES)
    assert {p.relative_to(resources).as_posix() for p in resources.rglob('*') if p.is_file()}==expected
