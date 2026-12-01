import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import time
from PySide6.QtCore import Qt, QTimer, QThreadPool, QUrl, QRect, Signal, QLockFile
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QTabWidget, QFormLayout, QSpinBox, QCheckBox,
    QFileDialog, QMessageBox, QLineEdit, QSlider, QAbstractItemView, QScrollArea)
from .core import Library, Gate
from .audio import AudioLease, AudioQueue
from .detection import Scan, click

STYLE = '''
QWidget { background: #111820; color: #e8eef1; font: 14px "DejaVu Sans"; }
QMainWindow { background: #111820; }
QLabel#heading { font-size: 30px; font-weight: bold; }
QLabel#muted { color: #a8b6c2; }
QPushButton { background: #253442; padding: 11px 17px; border-radius: 7px; }
QPushButton:hover { background: #365366; }
QPushButton#primary { background: #287968; font-weight: bold; }
QPushButton:disabled { color: #687680; }
QLineEdit, QSpinBox, QListWidget { background: #18232d; padding: 9px; border: 1px solid #334452; border-radius: 6px; }
QListWidget::item { padding: 12px; }
QListWidget::item:selected { background: #286252; }
QTabBar::tab { padding: 12px 24px; background: #18232d; }
QTabBar::tab:selected { background: #286252; }
'''

class Window(QMainWindow):
    audio_done = Signal(str, int, str)
    def __init__(self, data_dir):
        super().__init__()
        self.lib = Library(data_dir)
        self.audio = AudioLease()
        self.audio_queue = AudioQueue(self.audio, self.audio_done.emit)
        self.audio_done.connect(self.audio_finished)
        self.audio_token = 0
        self.acquiring = False
        self.refreshing = False
        self.restoring = False
        self.close_requested = False
        self.close_ready = False
        self.bridge = None
        self.bridge_server = None
        self.browser_lease = None
        self.gate = Gate()
        self.film = None
        self.replacing = False
        self.monitoring = False
        self.busy = False
        self.generation = 0
        self.last_click = 0
        self.skip_seen = None
        self.pending_seek = None
        self.continuous = False
        self.setWindowTitle('Adreplacer · A better ad break')
        self.resize(1080, 800)
        body = QWidget(); self.setCentralWidget(body)
        layout = QVBoxLayout(body); layout.setContentsMargins(26, 22, 26, 22); layout.setSpacing(15)
        title = QLabel('Adreplacer'); title.setObjectName('heading'); layout.addWidget(title)
        subtitle = QLabel('Trade interruptions for curiosity. Keep your place.'); subtitle.setObjectName('muted'); layout.addWidget(subtitle)
        self.status = QLabel('Ready · Import a documentary to get started'); self.status.setWordWrap(True); layout.addWidget(self.status)
        actions = QHBoxLayout(); layout.addLayout(actions)
        self.monitor = QPushButton('Start screen monitoring (legacy)'); self.monitor.setObjectName('primary'); self.monitor.clicked.connect(self.toggle_monitor); actions.addWidget(self.monitor)
        demo = QPushButton('Test ad break'); demo.clicked.connect(self.start_break); actions.addWidget(demo)
        back = QPushButton('Return / restore audio (Esc)'); self.restore_button = back; back.clicked.connect(self.emergency); actions.addWidget(back)
        QShortcut(QKeySequence('Escape'), self, activated=self.emergency)
        tabs = QTabWidget(); layout.addWidget(tabs)
        watch = QWidget(); wl = QVBoxLayout(watch); tabs.addTab(watch, 'Watch')
        self.video = QVideoWidget(); self.video.setMinimumHeight(280); wl.addWidget(self.video)
        self.credit = QLabel('Local playback • No media bundled with the source code'); self.credit.setWordWrap(True); self.credit.setTextFormat(Qt.TextFormat.PlainText)
        credits = QScrollArea(); credits.setWidgetResizable(True); credits.setMaximumHeight(110); credits.setWidget(self.credit); wl.addWidget(credits)
        self.player = QMediaPlayer(self); self.output = QAudioOutput(self); self.output.setVolume(.7)
        self.player.setAudioOutput(self.output); self.player.setVideoOutput(self.video)
        self.player.positionChanged.connect(self.position_changed)
        self.player.mediaStatusChanged.connect(self.media_status)
        self.player.errorOccurred.connect(lambda *_: self.fail(self.player.errorString()))
        row = QHBoxLayout(); wl.addLayout(row)
        play = QPushButton('Play / pause'); play.clicked.connect(self.play_pause); row.addWidget(play)
        self.seek = QSlider(Qt.Orientation.Horizontal); self.seek.setRange(0, 0); self.seek.sliderReleased.connect(lambda: self.player.setPosition(self.seek.value())); row.addWidget(self.seek)
        self.elapsed = QLabel('0:00'); row.addWidget(self.elapsed)
        volume = QSlider(Qt.Orientation.Horizontal); volume.setRange(0,100); volume.setValue(70); volume.setMaximumWidth(130); volume.valueChanged.connect(lambda x: self.output.setVolume(x/100)); row.addWidget(QLabel('Volume')); row.addWidget(volume)
        self.player.durationChanged.connect(lambda n: self.seek.setRange(0,n))
        library = QWidget(); ll = QVBoxLayout(library); tabs.addTab(library, 'Documentaries')
        self.search = QLineEdit(); self.search.setPlaceholderText('Search your local documentaries'); self.search.textChanged.connect(self.render_library); ll.addWidget(self.search)
        self.list = QListWidget(); self.list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection); self.list.itemDoubleClicked.connect(lambda _: self.watch_selected()); ll.addWidget(self.list)
        row = QHBoxLayout(); ll.addLayout(row)
        for label, fn in [('Add local videos', self.import_files), ('Import downloaded catalog', self.import_catalog), ('Resume / watch selected', self.watch_selected), ('Remove from library', self.remove_selected)]:
            button = QPushButton(label); button.clicked.connect(fn); row.addWidget(button)
        queue_add = QPushButton('Add selected videos to queue'); queue_add.clicked.connect(self.enqueue_selected); ll.addWidget(queue_add)
        self.count = QLabel(); ll.addWidget(self.count)
        queue_page = QWidget(); ql = QVBoxLayout(queue_page); tabs.addTab(queue_page, 'Queue')
        note = QLabel('Queued videos play first. Then the remaining library plays. Once every available film is finished, the whole library starts again.'); note.setWordWrap(True); ql.addWidget(note)
        self.shuffle = QCheckBox('Shuffle upcoming videos (keep the current resume position)')
        self.shuffle.setChecked(self.lib.data['settings']['shuffle']); self.shuffle.toggled.connect(self.set_shuffle); ql.addWidget(self.shuffle)
        self.queue_list = QListWidget(); ql.addWidget(self.queue_list)
        controls = QHBoxLayout(); ql.addLayout(controls)
        for label, fn in [('Play queue', self.play_queue), ('Move up', lambda: self.move_queue(-1)), ('Move down', lambda: self.move_queue(1)), ('Remove from queue', self.dequeue_selected)]:
            button=QPushButton(label); button.clicked.connect(fn); controls.addWidget(button)
        self.queue_status = QLabel(); ql.addWidget(self.queue_status)
        settings = QWidget(); form = QFormLayout(settings); self.settings_form = form; tabs.addTab(settings, 'Settings')
        self.rotation = QSpinBox(); self.rotation.setRange(1,200); self.rotation.setValue(self.lib.data['settings']['rotation']); self.rotation.hide()
        self.auto_skip = QCheckBox('Click a confirmed “Skip ad” button automatically'); self.auto_skip.setChecked(self.lib.data['settings']['auto_skip']); form.addRow(self.auto_skip)
        form.addRow(QLabel('Legacy screen scanning only · X11 / Windows; browser mode does not use this region'))
        self.region_fields = []
        for name, value in zip(['Screen region X', 'Screen region Y', 'Width', 'Height'], self.lib.data['settings']['region']):
            spin = QSpinBox(); spin.setRange(0 if len(self.region_fields)<2 else 20, 16000); spin.setValue(value); self.region_fields.append(spin); form.addRow(name,spin)
        save = QPushButton('Save settings'); save.clicked.connect(self.save_settings); form.addRow(save)
        help_label = QLabel('Automatic browser ad replacement works on Wayland through the browser companion. Keep the extension enabled and paired. If the desktop connection is unavailable, close other Adreplacer copies and reopen this app. The legacy screen-region settings require X11 + Tesseract on Linux and are unused in browser mode.'); help_label.setWordWrap(True); self.help_label = help_label; form.addRow(help_label)
        self.timer = QTimer(self); self.timer.setInterval(900); self.timer.timeout.connect(self.tick); self.timer.start()
        self.persist = QTimer(self); self.persist.setInterval(3000); self.persist.timeout.connect(self.save_progress); self.persist.start()
        self.render_library()
        self.update_monitor_control()
        if self.lib.data['films']:
            self.say(f"Ready · {len(self.lib.data['films'])} local documentaries · monitoring is off")

    def say(self, text):
        self.status.setText(text)

    def open_window(self):
        self.showNormal(); self.raise_(); self.activateWindow()

    def quit_app(self):
        self.close()

    def connect_browser_bridge(self):
        if self.close_requested or self.bridge:
            return
        from .bridge import BridgeState, serve
        if not hasattr(self, 'bridge_retry_timer'):
            self.bridge_retry_timer = QTimer(self)
            self.bridge_retry_timer.setInterval(1500)
            self.bridge_retry_timer.timeout.connect(self.connect_browser_bridge)
        try:
            state = BridgeState(self.lib.directory)
            server = serve(state)
        except OSError:
            self.say('Browser connection unavailable · retrying automatically while this window is open')
            self.bridge_retry_timer.start()
            return
        self.bridge_retry_timer.stop()
        self.setup_bridge(state, server)

    def setup_bridge(self, state, server):
        self.bridge, self.bridge_server = state, server
        self.help_label.setText('Browser mode uses the companion in Chrome, Brave, Edge and Firefox. YouTube, Prime Video, HBO Max, Hulu, Peacock, Paramount+, Tubi and Plex free Movies & Shows are enabled by default. Individual services can be disabled in companion settings. Subscription-service detection still needs live validation. Pair each browser once. No OCR setup is needed for browser mode, including on Wayland. Only the focused tab’s video ad is covered. Replacement runs while this desktop companion is open. Closing it stops playback and restores audio. The legacy screen-region controls are unused in browser mode. Keep the browser extension enabled and paired; no screen-capture permission is needed.')
        state.enabled = True  # Opening the desktop companion starts a new enabled session.
        self.update_monitor_control()
        for field in self.region_fields: field.setEnabled(False)
        state.auto_skip = self.auto_skip.isChecked()
        self.browser_enabled = QCheckBox('Enable browser ad replacement')
        self.browser_enabled.setChecked(state.enabled)
        self.browser_enabled.toggled.connect(self.set_browser_enabled)
        self.settings_form.insertRow(0, self.browser_enabled)
        pairing = QPushButton('Copy browser pairing code')
        pairing.clicked.connect(lambda: QApplication.clipboard().setText(state.token))
        self.settings_form.insertRow(1, pairing)
        prepare = QPushButton('Prepare automatically paired browser companions')
        prepare.clicked.connect(self.prepare_browser_companions)
        self.settings_form.insertRow(1, prepare)
        self.browser_timer = QTimer(self); self.browser_timer.setInterval(150)
        self.browser_timer.timeout.connect(self.browser_tick); self.browser_timer.start()
        self.say('Desktop companion on · close this window to turn Adreplacer off')

    def prepare_browser_companions(self):
        from .install import prepare_companions
        from PySide6.QtGui import QDesktopServices
        try:
            folder=prepare_companions(self.lib.directory,self.bridge.token)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
            self.say('Prepared companion folders opened. Load Chromium in Chrome/Brave/Edge or Firefox in Firefox; options will connect automatically on Linux.')
        except Exception as e:self.say(f'Could not prepare companions: {e}')

    def set_browser_enabled(self, enabled):
        if self.close_requested: return
        if not self.bridge: return
        if enabled:
            with self.bridge.lock: self.bridge.enabled = True
            self.say('Browser replacement enabled · waiting for a video ad in your paired browser')
        else:
            self.emergency()
        self.browser_enabled.blockSignals(True); self.browser_enabled.setChecked(enabled); self.browser_enabled.blockSignals(False)
        self.update_monitor_control()
        self.lib.data['settings']['browser_enabled'] = enabled
        try: self.lib.save()
        except Exception as e: self.say(f'Setting applies now but could not be saved: {e}')

    def browser_tick(self):
        if not self.bridge: return
        try:
            lease = self.bridge.current()
            if self.browser_lease and (not lease or lease['id'] != self.browser_lease):
                self.browser_lease = None
                self.stop_break()
            if not lease: return
            if self.browser_lease != lease['id']:
                self.browser_lease = lease['id']
                self.monitoring = False; self.generation += 1; self.update_monitor_control()
                film = self.lib.next_film()
                if not film: raise RuntimeError('No local documentary available')
                self.player.pause(); self.load(film)
                self.bridge.prepare(lease['id'], film)
                return
            ready = lease['ready_at'] > 0 and self.bridge.clock() - lease['ready_at'] < 1.8
            if ready:
                if not self.replacing and not self.acquiring and not self.restoring:
                    self.start_break()
            elif self.replacing or self.acquiring:
                self.stop_break()
            position = self.film['position'] if self.pending_seek is not None and self.film else self.player.position()
            self.bridge.publish(lease['id'], position, self.replacing and self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState)
        except ValueError:
            # A lease may expire between reads; the next tick performs restoration.
            return
        except Exception as e:
            self.fail(str(e))

    def render_library(self):
        self.list.clear()
        query = self.search.text().lower()
        self.visible_films = [f for f in self.lib.data['films'] if query in f['title'].lower()]
        for f in self.visible_films:
            status = 'Finished' if f['completed'] else f"{int(f['position']/60000)} min watched"
            if not Path(f['path']).is_file(): status = 'File missing'
            self.list.addItem(f"{f['title']}  ·  {status}\n{f['license']}")
        self.count.setText(f"{len(self.lib.data['films'])} local films · select multiple to queue · double-click to resume")
        self.render_queue()

    def render_queue(self):
        if not hasattr(self, 'queue_list'): return
        row=self.queue_list.currentRow(); self.queue_list.clear()
        films={f['path']:f for f in self.lib.data['films']}
        for path in self.lib.data['queue']:
            f=films.get(path)
            if f:
                label='missing file' if not Path(path).is_file() else ('already watched this cycle' if f['completed'] else f"resume at {int(f['position']/60000)} min")
                self.queue_list.addItem(f"{f['title']} · {label}")
            else:self.queue_list.addItem('Removed library entry')
        if row>=0:self.queue_list.setCurrentRow(min(row,self.queue_list.count()-1))
        done=sum(f['completed'] for f in self.lib.data['films'] if Path(f['path']).is_file())
        available=sum(Path(f['path']).is_file() for f in self.lib.data['films'])
        self.queue_status.setText(f"Cycle {self.lib.data['cycles']+1} · {done}/{available} films finished · missing files do not block looping")

    def enqueue_selected(self):
        self.lib.enqueue([self.visible_films[self.list.row(item)]['path'] for item in self.list.selectedItems()])
        self.render_queue()

    def set_shuffle(self, value):
        self.lib.data['settings']['shuffle']=value;self.lib.save();self.render_queue()

    def move_queue(self, direction):
        row=self.queue_list.currentRow();queue=self.lib.data['queue'];other=row+direction
        if 0<=row<len(queue) and 0<=other<len(queue):
            queue[row],queue[other]=queue[other],queue[row];self.lib.save();self.render_queue();self.queue_list.setCurrentRow(other)

    def dequeue_selected(self):
        row=self.queue_list.currentRow()
        if row>=0:
            self.lib.data['queue'].pop(row);self.lib.save();self.render_queue()

    def play_queue(self):
        if self.close_requested: return
        self.emergency();self.continuous=True
        film=self.lib.next_film()
        if film:self.load(film);self.player.play();self.say('Playing queue · completed videos advance automatically')
        else:self.say('Add a local video before playing the queue')

    def import_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, 'Import legally downloaded documentaries', '', 'Videos (*.mp4 *.mkv *.webm *.mov *.avi *.m4v)')
        for path in paths: self.lib.add(path)
        self.render_library()

    def import_catalog(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Choose downloaded library manifest', '', 'JSON (*.json)')
        if not path: return
        try:
            entries = json.loads(Path(path).read_text())
            for e in entries:
                media = (Path(path).parent / e['file']).resolve()
                if media.is_file(): self.lib.add(media, e['title'], e.get('credit',''), e.get('source',''), e.get('license','User supplied'))
            self.render_library()
        except Exception as e: self.say(f'Import failed: {e}')

    def remove_selected(self):
        i = self.list.currentRow()
        if i < 0: return
        f = self.visible_films[i]
        if f is self.film:
            self.emergency(); self.player.stop(); self.film = None
        self.lib.data['films'].remove(f); self.lib.data['queue']=[p for p in self.lib.data['queue'] if p!=f['path']]; self.lib.save(); self.render_library()

    def save_settings(self):
        self.emergency()
        self.lib.data['settings'].update(rotation=self.rotation.value(), auto_skip=self.auto_skip.isChecked(), region=[s.value() for s in self.region_fields])
        if self.bridge: self.bridge.auto_skip = self.auto_skip.isChecked()
        self.lib.save(); self.render_library(); self.say('Settings saved · click Enable ad replacement to resume' if self.bridge else 'Settings saved · legacy screen monitoring stopped')

    def load(self, film):
        if self.film is film and getattr(self, "loaded_cycle", -1) == self.lib.data["cycles"]: return
        self.save_progress()
        self.film = film
        self.loaded_cycle = self.lib.data["cycles"]
        self.pending_seek = film['position']
        self.player.setSource(QUrl.fromLocalFile(film['path']))
        self.credit.setText(f"{film['title']}\n{film['credit']} · {film['license']}\n{film['source']}")

    def watch_selected(self):
        if self.close_requested: return
        i = self.list.currentRow()
        if i < 0: return
        self.emergency()
        selected=self.lib.select(self.visible_films[i]); self.continuous=False
        if selected is self.film and self.player.mediaStatus()==QMediaPlayer.MediaStatus.EndOfMedia: self.player.setPosition(0)
        self.load(selected); self.player.play(); self.say('Watching from your local library')

    def play_pause(self):
        if self.close_requested: return
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState: self.player.pause()
        elif self.film: self.player.play()
        else:
            f = self.lib.next_film()
            if f: self.load(f); self.player.play()
            else: self.say('Import at least one local documentary first')

    def position_changed(self, value):
        if not self.seek.isSliderDown(): self.seek.setValue(value)
        self.elapsed.setText(f'{value//60000}:{value//1000%60:02d}')

    def save_progress(self):
        if (self.film and self.pending_seek is None and not self.film['completed']
                and getattr(self, 'loaded_cycle', self.lib.data['cycles']) == self.lib.data['cycles']):
            self.film['position'] = self.player.position()
            self.lib.save()

    def media_status(self, status):
        if status in (QMediaPlayer.MediaStatus.LoadedMedia, QMediaPlayer.MediaStatus.BufferedMedia) and self.pending_seek is not None:
            position, self.pending_seek = self.pending_seek, None
            self.player.setPosition(position)
        if status == QMediaPlayer.MediaStatus.EndOfMedia and self.film:
            self.lib.complete(self.film); self.render_library()
            if self.browser_lease and self.bridge:
                lease_id = self.browser_lease
                self.stop_break()
                f = self.lib.next_film()
                if f:
                    self.film = None; self.load(f)
                    try: self.bridge.prepare(lease_id, f)
                    except ValueError: pass
                return
            if self.replacing or self.continuous:
                f = self.lib.next_film()
                if f:
                    self.film = None; self.load(f); self.player.play()
                else: self.stop_break()

    def start_break(self):
        if self.close_requested: return
        if self.replacing or self.acquiring or self.restoring: return
        f = self.lib.next_film()
        if not f: self.gate.active = False; self.say('No downloaded documentaries · import one before starting'); return
        try:
            self.load(f)
            self.audio_token += 1
            self.acquiring = True
            self.audio_queue.submit('acquire', self.audio_token)
            self.say('Preparing ad break audio…')
        except Exception as e: self.fail(str(e))

    def stop_break(self):
        self.replacing = False
        self.acquiring = False
        self.audio_token += 1
        self.player.pause()
        self.restoring = True
        self.audio_queue.submit('restore', self.audio_token)
        try:
            self.save_progress()
        except Exception as e:
            self.say(f'Playback stopped; audio restoration requested. Could not save position: {e}')

    def emergency(self):
        self.continuous = False
        if self.bridge:
            self.bridge.disarm(); self.browser_lease = None
            self.browser_enabled.blockSignals(True); self.browser_enabled.setChecked(False); self.browser_enabled.blockSignals(False)
            self.lib.data['settings']['browser_enabled'] = False
        self.monitoring = False; self.generation += 1; self.gate = Gate(); self.skip_seen = None
        self.update_monitor_control(); self.stop_break()
        if self.bridge:
            try: self.lib.save()
            except Exception as e: self.say(f'Stopped; could not persist the disabled setting: {e}')

    def fail(self, message):
        self.emergency(); self.say('Stopped safely: ' + message + (' · AUDIO RESTORE PENDING: use Return again' if self.audio.original else ''))

    def update_monitor_control(self):
        if self.bridge:
            self.monitor.setText('Pause ad replacement' if self.bridge.enabled else 'Enable ad replacement')
        elif os.environ.get('XDG_SESSION_TYPE') == 'wayland':
            self.monitor.setText('Check browser connection')
        else:
            self.monitor.setText('Stop screen monitoring' if self.monitoring else 'Start screen monitoring (legacy)')

    def toggle_monitor(self):
        if self.close_requested: return
        if self.bridge:
            self.set_browser_enabled(not self.bridge.enabled)
            return
        if self.monitoring: self.emergency(); return
        if os.environ.get('XDG_SESSION_TYPE') == 'wayland':
            self.say('Automatic ad replacement on Wayland uses the browser companion. The desktop connection is unavailable; close other Adreplacer copies and reopen this app, then check your browser companion connection.'); return
        if not shutil.which('tesseract'): self.say('Install Tesseract OCR and add it to PATH before enabling monitoring.'); return
        if not self.lib.next_film(): self.say('Import a downloaded documentary first.'); return
        self.monitoring = True; self.update_monitor_control(); self.say('Monitoring the configured browser region · keep it unobstructed')

    def tick(self):
        try:
            if self.replacing and not self.refreshing:
                self.refreshing = True
                self.audio_queue.submit('refresh', self.audio_token)
            if not self.monitoring or self.busy or self.restoring: return
            region = QRect(*self.lib.data['settings']['region'])
            screen = QApplication.primaryScreen()
            bounds = QRect(0, 0, screen.size().width(), screen.size().height())
            if not bounds.contains(region): raise RuntimeError('Detection region is outside the primary screen')
            global_region = region.translated(screen.geometry().topLeft())
            if self.isVisible() and self.frameGeometry().intersects(global_region):
                raise RuntimeError('Move Adreplacer outside the detection region, then restart monitoring')
            pixmap = screen.grabWindow(0, region.x(), region.y(), region.width(), region.height())
            if pixmap.isNull(): raise RuntimeError('Screen capture is unavailable')
            self.busy = True
            generation = self.generation
            self.scan_started = time.monotonic()
            job = Scan(pixmap, (global_region.x(), global_region.y()))
            job.result.done.connect(lambda obs, err: self.scanned(obs, err, generation))
            self.job = job
            QThreadPool.globalInstance().start(job)
        except Exception as e: self.fail(str(e))

    def scanned(self, observation, error, generation):
        self.busy = False
        if generation != self.generation or not self.monitoring: return
        if self.restoring:
            self.gate = Gate(); self.skip_seen = None
            return
        if error: self.fail(error); return
        now = time.monotonic()
        if now - self.scan_started > 2: self.fail('OCR was too slow for safe automatic actions'); return
        try:
            action = self.gate.update(observation, now)
            if action == 'start': self.start_break()
            elif action == 'stop': self.stop_break()
            point = observation.skip
            region = QRect(*self.lib.data['settings']['region']).translated(QApplication.primaryScreen().geometry().topLeft())
            if point and self.auto_skip.isChecked() and self.gate.active and now-self.last_click > 4:
                previous = self.skip_seen
                if previous and abs(previous[0]-point[0]) < 12 and abs(previous[1]-point[1]) < 12:
                    if self.frameGeometry().intersects(region): raise RuntimeError('App overlaps skip detection area')
                    click(point)
                    self.last_click = now
                    self.skip_seen = None
                    # Keep mute/playback until subsequent scans confirm the ad is gone.
                    self.say('Clicked Skip ad · waiting for the ad indicator to clear')
                else: self.skip_seen = point
            else: self.skip_seen = None
        except Exception as e: self.fail(str(e))

    def audio_finished(self, operation, token, error):
        if operation == 'refresh': self.refreshing = False
        if token != self.audio_token: return
        if operation == 'acquire':
            self.acquiring = False
            if error: self.fail(error); return
            if self.browser_lease and self.bridge:
                lease = self.bridge.current()
                if not lease or lease['id'] != self.browser_lease or self.bridge.clock()-lease['ready_at'] >= 1.8:
                    self.stop_break(); return
            self.replacing = True
            self.player.play()
            self.say('Ad break · documentary playing · other application sessions muted')
        elif operation == 'refresh' and error:
            self.fail(error)
        elif operation == 'restore':
            self.restoring = False
            if error:
                self.say(error + ' · Click Return to retry audio restoration' + (' and finish closing' if self.close_requested else ''))
            elif self.close_requested:
                self.close_ready = True
                self.close()

    def closeEvent(self, event):
        if self.close_ready:
            self.audio_queue.executor.shutdown(wait=False)
            if self.bridge: self.bridge.disarm()
            if self.bridge_server:
                self.bridge_server.shutdown(); self.bridge_server.server_close()
            event.accept()
            QApplication.instance().quit()
            return
        event.ignore()
        self.close_requested = True
        # Keep shutdown pending until restoration succeeds. Only recovery remains interactive.
        for kind in (QPushButton, QCheckBox, QListWidget, QLineEdit, QSpinBox, QSlider):
            for control in self.findChildren(kind):
                if control is not self.restore_button: control.setEnabled(False)
        self.timer.stop(); self.persist.stop()
        if hasattr(self, 'browser_timer'): self.browser_timer.stop()
        if hasattr(self, 'bridge_retry_timer'): self.bridge_retry_timer.stop()
        self.emergency()


def main():
    parser = argparse.ArgumentParser()
    from .install import runtime_data_dir
    parser.add_argument('--data-dir', default=str(runtime_data_dir()))
    parser.add_argument('--test-services', action='store_true')
    parser.add_argument('--browser', choices=['brave','chrome','edge','firefox'], default='brave')
    parser.add_argument('--setup', action='store_true')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--smoke-test', action='store_true')
    parser.add_argument('--background', action='store_true', help=argparse.SUPPRESS)  # Legacy flag: always show the desktop window.
    parser.add_argument('--no-browser-bridge', action='store_true')
    args = parser.parse_args()
    if args.test_services:
        from .test_launcher import launch
        launch(args.browser)
        return
    if args.setup or (getattr(sys,'frozen',False) and not args.run and not args.smoke_test):
        from .setup_ui import main as setup_main
        return setup_main(args.data_dir, args.smoke_test)
    app = QApplication(sys.argv[:1]); app.setStyleSheet(STYLE)
    Path(args.data_dir).mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(Path(args.data_dir) / 'app.lock'))
    socket_name = str(Path(args.data_dir).resolve() / 'window.sock')
    if not lock.tryLock(0):
        client=QLocalSocket();client.connectToServer(socket_name)
        if client.waitForConnected(700):
            client.write(b'show');client.waitForBytesWritten(700);client.disconnectFromServer()
        else:print('Adreplacer is already running. Open its existing desktop window.', flush=True)
        return
    window = Window(args.data_dir)
    activation = QLocalServer()
    activation.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    QLocalServer.removeServer(socket_name)
    def activate_window():
        connection=activation.nextPendingConnection()
        def receive():
            if bytes(connection.readAll())==b'show':window.open_window()
            connection.disconnectFromServer()
        connection.readyRead.connect(receive)
        connection.disconnected.connect(connection.deleteLater)
        QTimer.singleShot(1000,connection,connection.disconnectFromServer)
    activation.newConnection.connect(activate_window)
    if not activation.listen(socket_name):window.say('Desktop activation unavailable; use the existing desktop window')
    if not args.smoke_test and not args.no_browser_bridge:
        window.connect_browser_bridge()
    app.setQuitOnLastWindowClosed(True)
    window.show()
    signal.signal(signal.SIGTERM, lambda *_: window.quit_app())
    signal.signal(signal.SIGINT, lambda *_: window.quit_app())
    if args.smoke_test:
        QTimer.singleShot(500, app.quit)
    sys.exit(app.exec())

if __name__ == '__main__': main()
