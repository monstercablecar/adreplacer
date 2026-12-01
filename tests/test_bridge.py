import json
from pathlib import Path
import threading
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import pytest
from adreplacer.bridge import BridgeState, serve, parse_range

@pytest.fixture
def state(tmp_path):
    now=[100.0]
    s=BridgeState(tmp_path,clock=lambda:now[0]);s.now=now
    return s

def prepare(state,tmp_path):
    result=state.claim('browser:tab:document-123')
    media=tmp_path/'film.mp4';media.write_bytes(b'0123456789')
    state.prepare(result['lease'],dict(path=str(media),title='Title',credit='Credit',source='Source',license='CC0',position=0))
    return state.snapshot(result['lease'])

def test_expired_lease_cannot_revive_or_end_new_owner(state,tmp_path):
    old=prepare(state,tmp_path)
    state.now[0]+=4
    with pytest.raises(ValueError):state.beat(old['lease'])
    new=state.claim('different-browser-document')
    with pytest.raises(ValueError):state.release(old['lease'])
    assert state.current()['id']==new['lease']

def test_renderer_readiness_bound_to_film(state,tmp_path):
    first=prepare(state,tmp_path)
    state.beat(first['lease'],'wrong-film')
    assert state.current()['ready_at']==0
    state.beat(first['lease'],first['film'])
    assert state.current()['ready_at']==100
    state.prepare(first['lease'],dict(path=str(tmp_path/'film.mp4'),title='next',credit='',source='',license='',position=0))
    assert state.current()['ready_at']==0
    assert state.media_path(first['media'].rsplit('/',1)[1]) is None

def test_stop_disarms_and_revokes_media(state,tmp_path):
    prepared=prepare(state,tmp_path);cap=prepared['media'].rsplit('/',1)[1]
    assert state.media_path(cap)
    state.disarm()
    assert state.media_path(cap) is None
    assert state.claim('browser:tab:document-123')=={'enabled':False}

def test_ranges():
    assert parse_range('bytes=2-5',10)==(2,5,True)
    assert parse_range('bytes=-3',10)==(7,9,True)
    for value in ['bytes=999-','bytes=0-1,4-5','bytes=-0','garbage']:
        with pytest.raises(ValueError):parse_range(value,10)

def test_http_auth_host_origin_range_and_revocation(state,tmp_path):
    prepared=prepare(state,tmp_path);server=serve(state,0)
    base=f'http://127.0.0.1:{server.server_port}'
    def command(path,body,headers=None):
        return urlopen(Request(base+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+state.token,**(headers or {})}),timeout=2)
    try:
        for headers in [{'Authorization':'Bearer wrong'},{'Host':'evil.example'},{'Origin':'https://www.youtube.com'},{'Origin':'chrome-extension://'+'b'*32}]:
            with pytest.raises(HTTPError) as error:command('/state',{'lease':prepared['lease']},headers)
            assert error.value.code==403
        origin='chrome-extension://'+'a'*32
        assert json.load(command('/pair',{'origin':origin}))['paired']
        assert json.load(command('/state',{'lease':prepared['lease']},{'Origin':origin}))['lease']==prepared['lease']
        cap=state.current()['cap']
        with urlopen(Request(base+'/media/'+cap,headers={'Range':'bytes=2-5'})) as r:
            assert r.status==206 and r.read()==b'2345'
        with pytest.raises(HTTPError) as error:urlopen(Request(base+'/media/'+cap,headers={'Range':'bytes=100-'}))
        assert error.value.code==416
        state.release(prepared['lease'])
        with pytest.raises(HTTPError) as error:urlopen(base+'/media/'+cap)
        assert error.value.code==404
        with pytest.raises(HTTPError):urlopen(base+'/media/../../etc/passwd')
    finally:server.shutdown();server.server_close()
