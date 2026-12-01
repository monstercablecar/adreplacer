import os
import pytest
from adreplacer.core import Gate, Observation, Library, classify
from adreplacer.audio import AudioLease

def test_debounce_timeout_and_invalid_capture():
    gate = Gate()
    assert gate.update(Observation(True), 0) is None
    assert gate.update(Observation(True), 1) == 'start'
    assert gate.update(Observation(False), 2) is None
    assert gate.update(Observation(True), 3) is None
    assert gate.update(Observation(valid=False), 4) == 'stop'
    gate.update(Observation(True), 5)
    assert gate.update(Observation(True), 6) == 'start'
    assert gate.update(Observation(True), 190) == 'stop'
    assert gate.update(Observation(True), 191) is None

def test_end_needs_three_clear_frames():
    g = Gate(); g.update(Observation(True),0); g.update(Observation(True),1)
    assert g.update(Observation(),2) is None
    assert g.update(Observation(),3) is None
    assert g.update(Observation(),4) == 'stop'

def test_skip_requires_full_confident_label():
    def word(text, left, confidence=95):
        return dict(text=text, left=left, top=10, width=30, height=20, conf=confidence)
    assert classify([word('Skip',0)]).skip is None
    assert classify([word('Skip',0),word('ad',40)]).skip == (35,20)
    assert classify([word('Skip',0),word('ad',40,30)]).skip is None
    assert classify([word('Skip',0),word('intro',40)]).skip is None

def test_rotation_resume_and_missing_files(tmp_path):
    lib = Library(tmp_path/'state'); lib.data['settings']['rotation'] = 2
    for i in range(3):
        p=tmp_path/f'{i}.mp4'; p.touch(); lib.add(p)
    first=lib.next_film(); first['position']=17000; lib.save()
    assert Library(tmp_path/'state').next_film()['position']==17000
    first['completed']=True
    second=lib.next_film(); assert second is not first
    second['completed']=True
    assert lib.next_film()['title']=='2'
    (tmp_path/'2.mp4').unlink()
    assert lib.next_film()['title'] in ('0','1')

class Backend:
    def __init__(self):
        self.states={'a':(False,'42'),'b':(True,'43'),'self':(False,str(os.getpid()))}
        self.fail=False
    def sessions(self): return self.states.copy()
    def mute(self,key,value):
        if self.fail and key=='a': raise RuntimeError('disconnected')
        self.states[key]=(value,self.states[key][1])

def test_audio_preserves_existing_mutes_and_handles_new_sessions():
    b=Backend(); lease=AudioLease(b); lease.acquire()
    assert b.states['a'][0] and not b.states['self'][0]
    b.states['new']=(False,'44'); lease.refresh(); assert b.states['new'][0]
    del b.states['b']; lease.restore()
    assert not b.states['a'][0] and not b.states['new'][0]
    assert not lease.original

def test_failed_restoration_can_be_retried():
    b=Backend(); lease=AudioLease(b); lease.acquire(); b.fail=True
    with pytest.raises(RuntimeError): lease.restore()
    assert 'a' in lease.original
    b.fail=False; lease.restore(); assert not b.states['a'][0]

def test_skip_rejects_intervening_low_confidence_words_and_large_gaps():
    def w(text,x,conf=95): return dict(text=text,left=x,top=0,width=30,height=20,conf=conf)
    assert classify([w('Skip',0),w('intro',40,20),w('ad',80)]).skip is None
    assert classify([w('Skip',0),w('ad',500)]).skip is None

def test_no_audio_backend_access_without_lease():
    class Unavailable:
        def sessions(self): raise AssertionError('must not query')
    AudioLease(Unavailable()).restore()

def test_audio_queue_serializes_restore_after_slow_acquire():
    import threading
    from adreplacer.audio import AudioQueue
    entered=threading.Event(); release=threading.Event(); restored=threading.Event()
    class Slow(Backend):
        def mute(self,key,value):
            if value and key=='a': entered.set(); assert release.wait(2)
            super().mute(key,value)
    b=Slow(); lease=AudioLease(b)
    q=AudioQueue(lease,lambda op,t,e: restored.set() if op=='restore' else None)
    q.submit('acquire',1); assert entered.wait(2)
    q.submit('restore',2); release.set(); assert restored.wait(2)
    q.executor.shutdown()
    assert not b.states['a'][0]

def test_global_cycle_queue_priority_and_no_early_reset(tmp_path):
    lib=Library(tmp_path/'state');lib.data['settings']['rotation']=1
    for i in range(3):
        path=tmp_path/f'{i}.mp4';path.touch();lib.add(path)
    films=lib.data['films'];lib.enqueue([films[2]['path'],films[1]['path']])
    assert lib.next_film() is films[2]
    lib.complete(films[2]);assert lib.next_film() is films[1]
    lib.complete(films[1]);assert lib.next_film() is films[0]
    assert films[1]['completed'] and films[2]['completed']
    lib.complete(films[0]);assert lib.next_film() is films[0]
    assert lib.data['cycles']==1 and all(not f['completed'] and f['position']==0 for f in films)

def test_shuffle_preserves_resume_and_finishes_each_film_before_repeat(tmp_path):
    lib=Library(tmp_path/'state');lib.data['settings']['shuffle']=True
    for i in range(5):
        path=tmp_path/f'{i}.mp4';path.touch();lib.add(path)
    first=lib.next_film();first['position']=32100;lib.save()
    reopened=Library(tmp_path/'state');assert reopened.next_film()['path']==first['path']
    assert reopened.next_film()['position']==32100
    watched=[]
    for _ in range(5):
        film=reopened.next_film();assert film['path'] not in watched
        watched.append(film['path']);reopened.complete(film)
    assert reopened.next_film() and reopened.data['cycles']==1

def test_native_pipewire_stream_resolves_owner_pid(monkeypatch):
    import json
    from adreplacer.audio import LinuxAudio
    streams=[{'index':9,'mute':False,'properties':{'client.id':'108','media.name':'Adreplacer'}}]
    objects=[{'id':108,'type':'PipeWire:Interface:Client','info':{'props':{'pipewire.sec.pid':os.getpid()}}}]
    monkeypatch.setattr('subprocess.check_output',lambda cmd,**kw:json.dumps(objects if cmd[0]=='pw-dump' else streams).encode())
    backend=LinuxAudio();calls=[];backend.mute=lambda *args:calls.append(args)
    lease=AudioLease(backend);lease.acquire();lease.refresh();lease.restore()
    assert calls==[]

def test_unknown_audio_owner_stops_before_muting(monkeypatch):
    import json
    from adreplacer.audio import LinuxAudio
    monkeypatch.setattr('subprocess.check_output',lambda cmd,**kw:json.dumps([] if cmd[0]=='pw-dump' else [{'index':9,'mute':False,'properties':{}}]).encode())
    with pytest.raises(RuntimeError,match='safely identify'):AudioLease(LinuxAudio()).acquire()

@pytest.mark.parametrize('lookup_fails',[False,True])
def test_restore_known_stream_despite_unknown_owner(monkeypatch,lookup_fails):
    import json,subprocess
    from adreplacer.audio import LinuxAudio
    streams=[{'index':9,'mute':False,'properties':{'client.id':'108'}}]
    def read(cmd,**kw):
        if cmd[0]=='pw-dump':
            if lookup_fails and len(streams)>1:raise subprocess.TimeoutExpired(cmd,3)
            return json.dumps([{'id':108,'type':'PipeWire:Interface:Client','info':{'props':{'pipewire.sec.pid':999999}}}]).encode()
        return json.dumps(streams).encode()
    monkeypatch.setattr('subprocess.check_output',read)
    backend=LinuxAudio()
    def mute(key,value):
        next(s for s in streams if s['index']==key[0])['mute']=value
    backend.mute=mute;lease=AudioLease(backend);lease.acquire();assert streams[0]['mute']
    streams.append({'index':10,'mute':False,'properties':{}})
    with pytest.raises(RuntimeError):lease.refresh()
    lease.restore();assert not streams[0]['mute'] and not lease.original


def test_restore_success_without_state_change_keeps_retry_record(monkeypatch):
    monkeypatch.setattr('adreplacer.audio.time.sleep',lambda _:None)
    b=Backend();lease=AudioLease(b);lease.acquire()
    real_mute=b.mute;b.mute=lambda *args:None
    with pytest.raises(RuntimeError,match='original value'):lease.restore()
    assert lease.original=={'a':False}
    assert b.states['a'][0] and b.states['b'][0]
    with pytest.raises(RuntimeError):lease.acquire()
    assert not lease.active
    b.mute=real_mute;lease.restore();assert not b.states['a'][0] and not lease.original


def test_restore_readback_failure_preserves_baseline_for_retry():
    b=Backend();lease=AudioLease(b);lease.acquire()
    original_sessions=b.sessions;reads=[0]
    def sessions():
        reads[0]+=1
        if reads[0]>1:raise RuntimeError('readback unavailable')
        return original_sessions()
    b.sessions=sessions
    with pytest.raises(RuntimeError,match='verify restored audio'):lease.restore()
    assert lease.original['a'] is False and lease.original['b'] is True
    b.sessions=original_sessions;lease.restore();assert not lease.original


def test_linux_identity_survives_metadata_changes_and_rejects_recycled_stream(monkeypatch):
    import json
    from adreplacer.audio import LinuxAudio
    stream={'index':9,'client':'20','mute':False,'properties':{'application.process.id':'42','object.serial':'100','application.name':'Browser','module-stream-restore.id':'old'}}
    monkeypatch.setattr('subprocess.check_output',lambda *args,**kw:json.dumps([stream]).encode())
    backend=LinuxAudio();lease=AudioLease(backend)
    backend.mute=lambda identity,value:stream.update(mute=value)
    original=next(iter(backend.sessions()));lease.acquire()
    stream['properties'].update({'application.name':'New title','module-stream-restore.id':'new'})
    assert next(iter(backend.sessions()))==original
    lease.restore();assert not stream['mute'] and not lease.original
    lease.acquire();stream['properties']['object.serial']='101'
    assert next(iter(backend.sessions()))!=original
    calls=[];backend.mute=lambda *args:calls.append(args)
    lease.restore();assert not calls  # Never restore a different stream generation.


def test_restore_accepts_delayed_successful_readback(monkeypatch):
    b=Backend();lease=AudioLease(b);lease.acquire();pending=[]
    real_mute=b.mute
    b.mute=lambda identity,value:pending.append((identity,value))
    waits=[]
    def advance(delay):
        waits.append(delay)
        for identity,value in pending:real_mute(identity,value)
        pending.clear()
    monkeypatch.setattr('adreplacer.audio.time.sleep',advance)
    lease.restore()
    assert waits and not lease.original and not b.states['a'][0] and b.states['b'][0]
