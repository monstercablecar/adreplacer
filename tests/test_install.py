import json
import os
from pathlib import Path
import pytest
from adreplacer.install import private_directory,install_executable,prepare_companions,verify_media,register_media,write_launcher
from adreplacer.bridge import BridgeState

def test_installer_rejects_symlinks_and_unowned_folders(tmp_path):
    other=tmp_path/'other';other.mkdir();link=tmp_path/'link';link.symlink_to(other)
    with pytest.raises(ValueError):private_directory(link/'child')
    root=tmp_path/'install';(root/'app').mkdir(parents=True);(root/'app/keep').write_text('user data')
    fake=tmp_path/'exe';fake.write_bytes(b'executable')
    with pytest.raises(ValueError):install_executable(root,fake)
    assert (root/'app/keep').read_text()=='user data'

def test_install_preserves_library_and_uses_atomic_owned_targets(tmp_path):
    root=tmp_path/'my app';root.mkdir();(root/'state.json').write_text('existing library')
    fake=tmp_path/'exe';fake.write_bytes(b'first version')
    exe=install_executable(root,fake);assert exe.read_bytes()==b'first version'
    assert (root/'state.json').read_text()=='existing library'
    with pytest.raises(FileNotFoundError):install_executable(root,tmp_path/'missing')
    assert exe.read_bytes()==b'first version'
    launcher=write_launcher(exe,root,tmp_path/'launchers')
    assert '"'+str(exe)+'"' in launcher.read_text()

def test_prepared_companions_are_private_and_seed_is_not_web_accessible(tmp_path):
    root=tmp_path/'data';state=BridgeState(root)
    dest=prepare_companions(root,state.token)
    for browser in ('chromium','firefox'):
        folder=dest/browser;seed=folder/'local-pairing.json'
        if os.name=='nt':assert not seed.exists()  # Manual pairing until ACL acceptance.
        else:
            assert json.loads(seed.read_text())['token']==state.token
            assert seed.stat().st_mode&0o777==0o600
            assert folder.stat().st_mode&0o777==0o700
        manifest=json.loads((folder/'manifest.json').read_text())
        assert not any('local-pairing.json' in r['resources'] for r in manifest['web_accessible_resources'])
    assert not Path('browser/chromium/local-pairing.json').exists()

def test_media_verification_rejects_partial_and_changed_files(tmp_path,monkeypatch):
    import hashlib
    import adreplacer.install as install
    expected=b'complete video'
    metadata=dict(title='Film',file='film.mp4',bytes=len(expected),sha256=hashlib.sha256(expected).hexdigest())
    monkeypatch.setattr(install,'catalog',lambda:[metadata])
    (tmp_path/'film.mp4').write_bytes(b'partial')
    assert verify_media(tmp_path)==[]
    (tmp_path/'film.mp4').write_bytes(b'x'*len(expected))
    assert verify_media(tmp_path)==[]
    (tmp_path/'film.mp4').write_bytes(expected)
    found=verify_media(tmp_path);assert len(found)==1 and Path(found[0]['path']).is_absolute()

def test_token_symlink_rejected(tmp_path):
    target=tmp_path/'secret';target.write_text('do not change')
    root=tmp_path/'data';root.mkdir();(root/'bridge-token').symlink_to(target)
    with pytest.raises(ValueError):BridgeState(root)
    assert target.read_text()=='do not change'

def test_interrupted_promotion_can_be_retried(tmp_path,monkeypatch):
    import adreplacer.install as install
    original=install.atomic_file;root=tmp_path/'installed';source=tmp_path/'exe';source.write_bytes(b'executable')
    def fail_final(path,data,mode=0o600):
        if Path(path).name=='installation.json' and json.loads(data).get('status')=='installed':raise OSError('interrupted after promotion')
        return original(path,data,mode)
    monkeypatch.setattr(install,'atomic_file',fail_final)
    with pytest.raises(OSError):install.install_executable(root,source)
    assert json.loads((root/'installation.json').read_text())['status']=='installing'
    monkeypatch.setattr(install,'atomic_file',original)
    assert install.install_executable(root,source).read_bytes()==b'executable'
    assert json.loads((root/'installation.json').read_text())['status']=='installed'

def test_release_staging_uses_correct_manifests_and_excludes_stale_files(tmp_path):
    import shutil
    from scripts.build_installer import stage_companions,FILES
    source=tmp_path/'browser';shutil.copytree('browser',source)
    (source/'chromium/stale-file.txt').write_text('not for release')
    target=tmp_path/'staged';stage_companions(source,target)
    for browser in ('chromium','firefox'):
        assert {p.name for p in (target/browser).iterdir()}==set(FILES)
    (source/'firefox/local-pairing.json').write_text('{"token":"secret"}')
    with pytest.raises(RuntimeError):stage_companions(source,tmp_path/'rejected')

def test_prime_manifest_keeps_injection_scoped_and_resources_origin_only():
    from urllib.parse import urlsplit
    for browser in ('chromium','firefox'):
        manifest=json.loads((Path('browser')/browser/'manifest.json').read_text())
        assert 'https://www.amazon.com/gp/video/*' in manifest['content_scripts'][0]['matches']
        assert 'https://www.amazon.com/*' not in manifest['content_scripts'][0]['matches']
        assert all(urlsplit(pattern).path=='/*' for resource in manifest['web_accessible_resources'] for pattern in resource['matches'])

def test_desktop_shortcut_opens_interface_instead_of_background(tmp_path):
    from adreplacer.install import write_desktop_shortcut
    shortcut=write_desktop_shortcut(tmp_path/'Adreplacer',tmp_path/'data',tmp_path/'Desktop')
    text=shortcut.read_text();assert '--run --data-dir' in text and '--background' not in text
    if os.name!='nt':assert shortcut.stat().st_mode & 0o100


def test_plex_companion_permissions_are_hosted_desktop_only():
    for browser in ('chromium','firefox'):
        manifest=json.loads((Path('browser')/browser/'manifest.json').read_text())
        matches=manifest['content_scripts'][0]['matches']
        assert 'https://app.plex.tv/desktop/*' in matches
        assert 'https://app.plex.tv/*' not in matches
        assert 'https://app.plex.tv/desktop/*' in manifest['host_permissions']
        assert ('debugger' in manifest['permissions']) == (browser=='chromium')
        assert set(manifest['permissions'])==({'storage','debugger'} if browser=='chromium' else {'storage'})
        assert 'nativeMessaging' not in manifest['permissions']
        assert 'https://tubitv.com/*' in matches


def test_test_shortcut_preserves_unowned_and_rejects_links(tmp_path):
    from adreplacer.install import write_test_shortcut
    directory=tmp_path/'Desktop';directory.mkdir()
    shortcut=directory/('Adreplacer Test.cmd' if os.name=='nt' else 'adreplacer-test.desktop');shortcut.write_text('user shortcut')
    with pytest.raises(ValueError):write_test_shortcut(tmp_path/'app',directory)
    assert shortcut.read_text()=='user shortcut'
    shortcut.unlink();target=tmp_path/'keep';target.write_text('X-Adreplacer-Owned=true')
    shortcut.symlink_to(target)
    with pytest.raises(ValueError):write_test_shortcut(tmp_path/'app',directory)
    assert target.read_text()=='X-Adreplacer-Owned=true'


def test_test_shortcut_quotes_path_and_is_executable(tmp_path):
    from adreplacer.install import write_test_shortcut
    shortcut=write_test_shortcut(tmp_path/'space app',tmp_path/'Desktop')
    assert ('rem Adreplacer-owned' if os.name=='nt' else 'Name=Adreplacer Test') in shortcut.read_text()
    assert '"'+str(tmp_path/'space app')+'" --test-services --browser brave' in shortcut.read_text()
    if os.name!='nt':assert shortcut.stat().st_mode&0o100
    with pytest.raises(ValueError):write_test_shortcut('bad\npath',tmp_path/'Desktop')


def test_installed_documentation_is_readable_and_preserves_unowned(tmp_path):
    from adreplacer.install import install_documentation
    root=tmp_path/'install'
    docs=install_documentation(root)
    assert 'Scope and invariants' in (docs/'AGENTS.md').read_text()
    assert (docs/'MANUAL-TESTING.md').is_file()
    (docs/'.adreplacer-owned').unlink()
    with pytest.raises(ValueError):install_documentation(root)


def test_all_app_launchers_open_window_even_with_legacy_background_argument(tmp_path):
    for background in (False,True):
        shortcut=write_launcher(tmp_path/'app',tmp_path/'data',tmp_path/'menu',background=background)
        text=shortcut.read_text()
        assert '--run --data-dir' in text and '--background' not in text
