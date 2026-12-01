"""Click-through per-user setup. Browser installation always uses browser approval."""
from pathlib import Path
import socket
import subprocess
import sys
from PySide6.QtCore import QThread, Signal, QUrl, QLockFile, QTimer
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QFileDialog, QProgressBar
from .install import (user_data_dir,private_directory,install_executable,prepare_companions,
                      write_launcher,write_desktop_shortcut,write_test_shortcut,verify_media,download_media,register_media)
from .bridge import BridgeState

class Job(QThread):
    progress=Signal(str,int);success=Signal(str);failure=Signal(str)
    def __init__(self,operation):super().__init__();self.operation=operation
    def run(self):
        try:self.success.emit(self.operation(self.progress.emit))
        except Exception as e:self.failure.emit(str(e))

class Setup(QWidget):
    def __init__(self,data_dir=None):
        super().__init__();self.root=Path(data_dir or user_data_dir());self.job=None
        self.setWindowTitle('Set up Adreplacer');self.resize(760,680)
        layout=QVBoxLayout(self);layout.setContentsMargins(30,25,30,25);layout.setSpacing(13)
        heading=QLabel('Make ad breaks worth watching');heading.setStyleSheet('font-size:27px;font-weight:bold');layout.addWidget(heading)
        label=QLabel('1. Install the desktop app\n2. Use downloaded films\n3. Approve your browser companion');layout.addWidget(label)
        text=QLabel('Installs for your account only. No administrator access, browser policy changes, or login autostart.\nThe companion still needs one browser installation approval. No copying pairing codes on Linux.');text.setWordWrap(True);layout.addWidget(text)
        location=QLabel('Install location: '+str(self.root));location.setWordWrap(True);layout.addWidget(location)
        self.install=QPushButton('Install desktop app and prepare companions');self.install.clicked.connect(self.do_install);layout.addWidget(self.install)
        layout.addWidget(QLabel('Downloaded documentary folder (existing files are reused, not streamed):'))
        row=QHBoxLayout();layout.addLayout(row)
        candidate=Path(sys.executable).parent.parent/'media' if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[1]/'media'
        self.media=QLineEdit(str(candidate if candidate.is_dir() else self.root/'media'));row.addWidget(self.media)
        choose=QPushButton('Choose folder');choose.clicked.connect(self.choose_media);row.addWidget(choose)
        row=QHBoxLayout();layout.addLayout(row)
        self.verify=QPushButton('Verify and use existing downloads');self.verify.clicked.connect(lambda:self.media_job(False));row.addWidget(self.verify)
        self.download=QPushButton('Download 40 films · 3.73 GB');self.download.clicked.connect(lambda:self.media_job(True));row.addWidget(self.download)
        self.status=QLabel('Ready. Existing films are verified during installation when available.');self.status.setWordWrap(True);layout.addWidget(self.status)
        self.bar=QProgressBar();self.bar.setRange(0,40);layout.addWidget(self.bar)
        row=QHBoxLayout();layout.addLayout(row)
        for label,name in [('Chrome / Brave / Edge companion','chromium'),('Firefox companion','firefox')]:
            button=QPushButton(label);button.clicked.connect(lambda checked=False,n=name:self.open_companion(n));row.addWidget(button)
        instructions=QLabel('Chrome / Brave / Edge: Extensions → Developer mode → Load unpacked → choose the prepared folder.\nFirefox: about:debugging → This Firefox → Load Temporary Add-on → choose manifest.json.\nThen open the companion’s options; it connects automatically. Firefox temporary installs last until restart. Store/signed distribution is not enabled yet.');instructions.setWordWrap(True);layout.addWidget(instructions)
        self.start=QPushButton('Open Adreplacer desktop companion');self.start.clicked.connect(self.launch);layout.addWidget(self.start)
        self.actions=[self.install,self.verify,self.download,self.start]

    def choose_media(self):
        path=QFileDialog.getExistingDirectory(self,'Choose downloaded documentary folder',self.media.text())
        if path:self.media.setText(path)
    def run_job(self,operation):
        if self.job and self.job.isRunning():return
        for button in self.actions:button.setEnabled(False)
        self.job=Job(operation);self.job.progress.connect(lambda text,n:(self.status.setText(text),self.bar.setValue(n)))
        self.job.success.connect(self.done);self.job.failure.connect(lambda text:self.done('Could not finish: '+text));self.job.start()
    def done(self,text):
        self.status.setText(text)
        for button in self.actions:button.setEnabled(True)
    def locked(self,operation):
        private_directory(self.root)
        lock=QLockFile(str(self.root/'app.lock'))
        if not lock.tryLock(0):raise RuntimeError('Close the installed Adreplacer window before changing its installation or library.')
        try:return operation()
        finally:lock.unlock()
    def do_install(self):
        media_folder=self.media.text()
        def operation(progress):
            def install():
                if not getattr(sys,'frozen',False):raise RuntimeError('Run the packaged Adreplacer-Setup executable to install. Source mode can use the app’s Prepare companions button.')
                progress('Installing desktop application…',0)
                exe=install_executable(self.root,sys.executable)
                bridge=BridgeState(self.root);prepare_companions(self.root,bridge.token)
                write_launcher(exe,self.root)
                write_desktop_shortcut(exe,self.root)
                write_test_shortcut(exe)
                films=verify_media(media_folder,progress)
                if films:register_media(self.root,films)
                return f'Installed. {len(films)} verified local films ready. Approve your companion, then start the app. No media is played from web links.'
            return self.locked(install)
        self.run_job(operation)
    def media_job(self,download):
        folder=self.root/'media' if download else Path(self.media.text())
        def operation(progress):
            def update():
                films=download_media(folder,progress) if download else verify_media(folder,progress)
                if not films:raise RuntimeError('No complete matching starter films found. Choose the downloaded media folder or Download 40 films.')
                register_media(self.root,films)
                return f'{len(films)} complete, checksum-verified local films registered. Ready for offline playback.'
            return self.locked(update)
        self.run_job(operation)
    def open_companion(self,name):
        folder=self.root/'companions'/name
        if not (folder/'manifest.json').is_file():self.status.setText('Install first to prepare the private, automatically paired companion.');return
        QApplication.clipboard().setText(str(folder))
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
        self.status.setText('Prepared folder opened and its path copied. Load this folder in the browser; then open companion options.')
    def launch(self):
        from .payload import installed_executable
        try:exe=installed_executable(self.root)
        except (OSError,ValueError,KeyError):self.status.setText('Install the desktop app first.');return
        try:
            with socket.create_connection(('127.0.0.1',38765),timeout=.5):
                self.status.setText('An Adreplacer instance is already running. Close its window before starting this installed copy.');return
        except OSError:pass
        log=(self.root/'runtime.log').open('ab')
        try:subprocess.Popen([str(exe),'--run','--data-dir',str(self.root)],cwd=self.root,stdout=log,stderr=log,start_new_session=True)
        finally:log.close()
        self.status.setText('Desktop launch requested. Keep the Adreplacer window open while replacing ads; closing it turns replacement off.')
    def closeEvent(self,event):
        if self.job and self.job.isRunning():
            self.status.setText('Setup is still working. Wait for the current file operation to finish before closing.');event.ignore()
        else:event.accept()

def main(data_dir=None,smoke=False):
    from .app import STYLE
    app=QApplication.instance() or QApplication([]);app.setStyleSheet(STYLE)
    window=Setup(data_dir);window.show()
    if smoke:QTimer.singleShot(500,app.quit)
    return app.exec()
