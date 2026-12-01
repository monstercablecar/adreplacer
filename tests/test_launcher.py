"""Manual-test launcher checks: no real browsers or user profiles are touched."""
from types import SimpleNamespace
import subprocess
import pytest
from adreplacer import test_launcher as launcher

@pytest.mark.parametrize('browser', launcher.BROWSERS)
def test_native_launch_passes_fixed_urls_without_shell(monkeypatch, browser):
    calls=[]
    monkeypatch.setattr(launcher.shutil,'which',lambda name:'/bin/'+name)
    monkeypatch.setattr(launcher.subprocess,'Popen',lambda args:calls.append(args))
    launcher.launch(browser)
    assert len(calls)==1
    assert calls[0][1] == ('-new-window' if browser=='firefox' else '--new-window')
    assert calls[0][2:]==[url for _,url in launcher.SERVICES]
    assert len(set(calls[0][2:]))==8

@pytest.mark.parametrize('browser', launcher.BROWSERS)
def test_flatpak_discovery(monkeypatch,browser):
    monkeypatch.setattr(launcher.shutil,'which',lambda name:'/bin/flatpak' if name=='flatpak' else None)
    calls=[]
    def run(args,**kwargs):
        calls.append(args);return SimpleNamespace(returncode=0)
    monkeypatch.setattr(launcher.subprocess,'run',run)
    assert launcher.browser_command(browser)==['/bin/flatpak','run',launcher.FLATPAKS[browser]]
    assert calls==[['/bin/flatpak','info','--user',launcher.FLATPAKS[browser]]]

def test_missing_browser_uses_default(monkeypatch):
    monkeypatch.setattr(launcher,'browser_command',lambda browser:None)
    urls=[];monkeypatch.setattr(launcher.webbrowser,'open_new_tab',urls.append)
    launcher.launch();assert urls==[u for _,u in launcher.SERVICES]

def test_discovery_timeout_falls_back(monkeypatch):
    monkeypatch.setattr(launcher.shutil,'which',lambda name:'/bin/flatpak' if name=='flatpak' else None)
    def fail(*args,**kwargs):raise subprocess.TimeoutExpired('flatpak',5)
    monkeypatch.setattr(launcher.subprocess,'run',fail)
    assert launcher.browser_command('brave') is None

def test_list_never_launches(monkeypatch,capsys):
    monkeypatch.setattr(launcher.sys,'argv',['test-launcher','--list'])
    monkeypatch.setattr(launcher,'launch',lambda *_:pytest.fail('launched'))
    launcher.main();assert len(capsys.readouterr().out.splitlines())==8
