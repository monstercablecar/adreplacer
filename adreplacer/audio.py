"""Per-session mute leases. Never change the device/master volume."""
import json
import os
import platform
import subprocess
import time

class LinuxAudio:
    def sessions(self):
        raw = subprocess.check_output(['pactl', '-f', 'json', 'list', 'sink-inputs'], timeout=3)
        streams = json.loads(raw)
        clients = {}
        if any(not s.get('properties', {}).get('application.process.id') for s in streams):
            # Native Qt PipeWire nodes omit PID; resolve their owning client.
            try:
                objects = json.loads(subprocess.check_output(['pw-dump'], timeout=3))
            except (OSError, subprocess.SubprocessError, ValueError):
                objects = []  # Restoration must still enumerate previously muted streams.
            for obj in objects:
                if obj.get('type') == 'PipeWire:Interface:Client':
                    props = obj.get('info', {}).get('props', {})
                    clients[str(obj['id'])] = str(props.get('pipewire.sec.pid', ''))
        result = {}
        for s in streams:
            props = s.get('properties', {})
            pid = str(props.get('application.process.id') or clients.get(str(props.get('client.id')), ''))
            # PipeWire object.serial and the client distinguish stream generations.
            # Display names and stream-restore labels can change while a stream is alive.
            # Keep raw PID separate from best-effort owner resolution so lookup failure
            # does not change the identity needed to restore a known stream.
            identity = (s['index'], str(props.get('application.process.id', '')),
                        str(props.get('object.serial', '')), str(s.get('client', props.get('client.id', ''))))
            result[identity] = (bool(s['mute']), pid)
        return result

    def mute(self, identity, value):
        subprocess.run(['pactl', 'set-sink-input-mute', str(identity[0]), str(int(value))], check=True, timeout=3)

class WindowsAudio:
    def sessions(self):
        from pycaw.pycaw import AudioUtilities
        self.handles = {}
        result = {}
        for s in AudioUtilities.GetAllSessions():
            key = s.InstanceIdentifier
            self.handles[key] = s.SimpleAudioVolume
            result[key] = (bool(s.SimpleAudioVolume.GetMute()), str(s.ProcessId))
        return result

    def mute(self, identity, value):
        self.handles[identity].SetMute(int(value), None)

class AudioLease:
    def __init__(self, backend=None):
        self.backend = backend or (WindowsAudio() if platform.system() == 'Windows' else LinuxAudio())
        self.original = {}
        self.active = False

    def acquire(self):
        if self.original:
            self.restore()  # Never overwrite a baseline whose restoration is still pending.
        self.active = True
        try:
            self.refresh()
        except Exception:
            self.restore()
            raise

    def refresh(self):
        if not self.active:
            return
        sessions = self.backend.sessions()
        if any(not pid for muted, pid in sessions.values()):
            raise RuntimeError('Cannot safely identify an audio stream; replacement stopped')
        for identity, (muted, pid) in sessions.items():
            if pid == str(os.getpid()):
                continue
            if identity not in self.original:
                self.original[identity] = muted
            if not muted:
                self.backend.mute(identity, True)

    def restore(self):
        self.active = False
        if not self.original:
            return
        try:
            sessions = self.backend.sessions()
        except Exception as e:
            raise RuntimeError(f'Cannot restore audio: {e}') from e
        command_errors = {}
        for identity, muted in self.original.items():
            if identity not in sessions:
                continue
            try:
                self.backend.mute(identity, muted)
            except Exception as e:
                command_errors[identity] = str(e)
        # A successful backend command is not confirmation. Verify the surviving
        # stream's state, allowing a short bounded delay for server propagation.
        for attempt in range(5):
            try:
                observed = self.backend.sessions()
            except Exception as e:
                raise RuntimeError(f'Cannot verify restored audio: {e}') from e
            for identity, muted in list(self.original.items()):
                if identity not in observed or observed[identity][0] == muted:
                    del self.original[identity]
            if not self.original:
                return
            if attempt < 4:
                time.sleep(.05)
        failures = [command_errors.get(identity, 'stream mute state did not return to its original value')
                    for identity in self.original]
        raise RuntimeError('Audio restore incomplete: ' + '; '.join(failures))



class AudioQueue:
    """One worker serializes acquire/refresh/restore, including COM initialization."""
    def __init__(self, lease, callback):
        from concurrent.futures import ThreadPoolExecutor
        self.lease, self.callback = lease, callback
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='audio')

    def submit(self, operation, token):
        def run():
            error = ''
            com = None
            try:
                if platform.system() == 'Windows':
                    import comtypes
                    com = comtypes
                    com.CoInitialize()
                getattr(self.lease, operation)()
            except Exception as e:
                error = str(e)
            finally:
                if com:
                    self.lease.backend.handles = {}
                    com.CoUninitialize()
            self.callback(operation, token, error)
        self.executor.submit(run)
