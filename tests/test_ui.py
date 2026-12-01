import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from adreplacer.app import Window

def test_restore_requested_even_when_position_save_fails(tmp_path):
    app=QApplication.instance() or QApplication([])
    window=Window(tmp_path)
    window.timer.stop(); window.persist.stop()
    calls=[]
    window.audio_queue.submit=lambda operation,token: calls.append(operation)
    def broken(): raise OSError('disk full')
    window.save_progress=broken
    window.replacing=True; window.monitoring=True
    window.emergency()
    assert calls==['restore']
    assert not window.replacing and not window.monitoring
    assert 'Could not save position' in window.status.text()
    window.audio_queue.executor.shutdown()
    window.deleteLater()
    app.processEvents()

def test_new_ad_is_reconfirmed_after_audio_restore(tmp_path):
    import time
    from adreplacer.core import Observation
    app=QApplication.instance() or QApplication([])
    w=Window(tmp_path);w.timer.stop();w.persist.stop()
    w.monitoring=True;w.restoring=True;w.scan_started=time.monotonic()
    started=[]
    w.start_break=lambda:started.append(True)
    w.scanned(Observation(True),'',w.generation)
    w.scanned(Observation(True),'',w.generation)
    assert not w.gate.active and not started
    w.audio_finished('restore',w.audio_token,'')
    w.scanned(Observation(True),'',w.generation)
    w.scanned(Observation(True),'',w.generation)
    assert started==[True]
    w.audio_queue.executor.shutdown();w.deleteLater();app.processEvents()

def test_bridge_requires_renderer_and_stops_on_renderer_loss(tmp_path):
    from adreplacer.bridge import BridgeState
    app=QApplication.instance() or QApplication([])
    w=Window(tmp_path/'ui');w.timer.stop();w.persist.stop()
    now=[100.0];state=BridgeState(tmp_path/'bridge',clock=lambda:now[0]);w.setup_bridge(state,None);w.browser_timer.stop()
    film=dict(path=str(tmp_path/'film.mp4'),title='film',credit='',license='',source='',position=0,completed=False)
    w.lib.next_film=lambda:film
    def load(f):w.film=f;w.pending_seek=None
    w.load=load
    starts=[];stops=[]
    def start():starts.append(True);w.acquiring=True
    def stop():stops.append(True);w.acquiring=False;w.replacing=False
    w.start_break=start;w.stop_break=stop
    lease=state.claim('browser-test-document')['lease'];w.browser_tick()
    w.browser_tick();assert not starts
    state.beat(lease,state.current()['film']);w.browser_tick();assert starts==[True]
    now[0]+=2;state.beat(lease);w.browser_tick();assert stops==[True]
    w.emergency();assert not state.enabled and not state.current()
    assert not state.claim('browser-test-document').get('lease')
    w.audio_queue.executor.shutdown();w.deleteLater();app.processEvents()

def test_delayed_acquire_after_emergency_cannot_start_playback(tmp_path):
    app=QApplication.instance() or QApplication([])
    w=Window(tmp_path);w.timer.stop();w.persist.stop();w.audio_queue.submit=lambda *args:None
    old=w.audio_token;w.acquiring=True
    w.emergency();w.audio_finished('acquire',old,'')
    assert not w.replacing and not w.acquiring
    w.audio_queue.executor.shutdown();w.deleteLater();app.processEvents()

def test_play_queue_after_manual_completion_keeps_new_cycle_at_zero(tmp_path):
    app=QApplication.instance() or QApplication([])
    w=Window(tmp_path/'state');w.timer.stop();w.persist.stop()
    w.audio_queue.submit=lambda *args:None
    for name in ('first.mp4','last.mp4'):
        path=tmp_path/name;path.touch();w.lib.add(path)
    first,last=w.lib.data['films']
    w.load(last);w.pending_seek=None
    # A completed player can still expose its terminal position after pause.
    class FinishedPlayer:
        def position(self):return 90000
        def pause(self):pass
        def setSource(self,source):self.source=source
        def play(self):pass
    real_player=w.player;w.player=FinishedPlayer()
    w.lib.complete(first);w.lib.complete(last)
    w.play_queue()
    assert w.lib.data['cycles']==1
    assert all(f['position']==0 and not f['completed'] for f in w.lib.data['films'])
    assert w.film is first and w.pending_seek==0
    w.load(last)
    assert w.pending_seek==0
    w.player=real_player
    w.audio_queue.executor.shutdown();w.deleteLater();app.processEvents()


def test_close_disarms_immediately_then_exits_after_audio_restore(tmp_path,monkeypatch):
    from PySide6.QtGui import QCloseEvent
    from adreplacer.bridge import BridgeState
    app=QApplication.instance() or QApplication([])
    w=Window(tmp_path/'ui');state=BridgeState(tmp_path/'bridge');w.setup_bridge(state,None)
    state.claim('browser-test-document')
    calls=[];w.audio_queue.submit=lambda op,token:calls.append((op,token))
    quits=[];monkeypatch.setattr(app,'quit',lambda:quits.append(True))
    w.show();event=QCloseEvent();w.closeEvent(event)
    assert not event.isAccepted() and w.close_requested and w.restoring
    assert w.isVisible() and not state.enabled and state.current() is None
    assert not w.timer.isActive() and not w.persist.isActive() and not w.browser_timer.isActive()
    assert calls==[('restore',w.audio_token)] and not quits
    w.audio_finished('restore',w.audio_token,'')
    assert quits==[True] and not w.isVisible()
    w.deleteLater();app.processEvents()


def test_failed_close_restore_keeps_controls_and_can_retry(tmp_path,monkeypatch):
    from PySide6.QtGui import QCloseEvent
    app=QApplication.instance() or QApplication([])
    w=Window(tmp_path);w.audio_queue.submit=lambda *args:None
    quits=[];monkeypatch.setattr(app,'quit',lambda:quits.append(True))
    w.show();w.closeEvent(QCloseEvent())
    w.audio_finished('restore',w.audio_token,'restore failed')
    assert w.isVisible() and not quits and w.close_requested and not w.close_ready
    assert 'retry audio restoration' in w.status.text()
    assert w.restore_button.isEnabled() and not w.monitor.isEnabled()
    before=w.audio_token
    w.start_break();w.play_queue();w.play_pause();w.toggle_monitor();w.set_browser_enabled(True)
    assert w.audio_token==before and not w.replacing and not w.monitoring
    w.restore_button.click();w.audio_finished('restore',w.audio_token,'')
    assert quits==[True]
    w.deleteLater();app.processEvents()


def test_opening_companion_enables_new_session_after_previous_stop(tmp_path):
    from adreplacer.bridge import BridgeState
    app=QApplication.instance() or QApplication([])
    w=Window(tmp_path/'ui');w.lib.data['settings']['browser_enabled']=False
    state=BridgeState(tmp_path/'bridge');w.setup_bridge(state,None)
    assert state.enabled and w.browser_enabled.isChecked()
    w.timer.stop();w.persist.stop();w.browser_timer.stop()
    w.audio_queue.executor.shutdown();w.deleteLater();app.processEvents()


def test_wayland_main_control_toggles_browser_mode_without_ocr(tmp_path,monkeypatch):
    from adreplacer.bridge import BridgeState
    app=QApplication.instance() or QApplication([])
    monkeypatch.setenv('XDG_SESSION_TYPE','wayland')
    w=Window(tmp_path/'ui');w.audio_queue.submit=lambda *args:None
    state=BridgeState(tmp_path/'bridge');w.setup_bridge(state,None)
    w.timer.stop();w.persist.stop();w.browser_timer.stop()
    monkeypatch.setattr('adreplacer.app.shutil.which',lambda _: (_ for _ in ()).throw(AssertionError('OCR lookup')))
    assert w.monitor.text()=='Pause ad replacement' and state.enabled
    assert all(not field.isEnabled() for field in w.region_fields)
    state.claim('browser-test-document')
    w.monitor.click()
    assert not state.enabled and state.current() is None
    assert w.monitor.text()=='Enable ad replacement' and not w.browser_enabled.isChecked()
    w.audio_finished('restore',w.audio_token,'')
    w.monitor.click()
    assert state.enabled and w.browser_enabled.isChecked() and not w.monitoring
    assert w.monitor.text()=='Pause ad replacement'
    assert 'Wayland automatic mode is unavailable' not in w.status.text()
    w.emergency();w.audio_queue.executor.shutdown();w.deleteLater();app.processEvents()


def test_wayland_without_bridge_explains_connection_requirement(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    monkeypatch.setenv('XDG_SESSION_TYPE','wayland')
    w=Window(tmp_path);w.timer.stop();w.persist.stop()
    w.toggle_monitor()
    assert not w.monitoring and 'browser companion' in w.status.text()
    assert 'connection is unavailable' in w.status.text()
    w.audio_queue.executor.shutdown();w.deleteLater();app.processEvents()


def test_browser_connection_retries_after_port_is_temporarily_busy(tmp_path,monkeypatch):
    import errno
    app=QApplication.instance() or QApplication([])
    w=Window(tmp_path);w.timer.stop();w.persist.stop();calls=[]
    server=object()
    def serve(state):
        calls.append(True)
        if len(calls)==1:raise OSError(errno.EADDRINUSE,'Address already in use')
        return server
    monkeypatch.setattr('adreplacer.bridge.serve',serve)
    w.connect_browser_bridge()
    assert w.bridge is None and w.bridge_retry_timer.isActive()
    assert 'retrying automatically' in w.status.text()
    w.connect_browser_bridge()
    assert w.bridge and w.bridge.enabled and w.bridge_server is server
    assert not w.bridge_retry_timer.isActive()
    w.browser_timer.stop();w.audio_queue.executor.shutdown();w.deleteLater();app.processEvents()


def test_pending_bridge_retry_cannot_start_after_close_requested(tmp_path,monkeypatch):
    from PySide6.QtGui import QCloseEvent
    app=QApplication.instance() or QApplication([])
    w=Window(tmp_path);w.timer.stop();w.persist.stop();w.audio_queue.submit=lambda *args:None
    def unavailable(_):raise OSError('port busy')
    monkeypatch.setattr('adreplacer.bridge.serve',unavailable)
    w.connect_browser_bridge();assert w.bridge_retry_timer.isActive()
    w.closeEvent(QCloseEvent())
    assert w.close_requested and not w.bridge_retry_timer.isActive()
    monkeypatch.setattr('adreplacer.bridge.serve',lambda _:(_ for _ in ()).throw(AssertionError('must not start')))
    w.connect_browser_bridge();assert w.bridge is None
    w.audio_queue.executor.shutdown();w.deleteLater();app.processEvents()
