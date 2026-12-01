"""Pure playback/detection policy; no desktop access."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
import random
import time

@dataclass
class Observation:
    ad: bool = False
    skip: tuple[int, int] | None = None
    valid: bool = True

class Gate:
    def __init__(self, starts=2, ends=3, max_seconds=180):
        self.starts, self.ends, self.max_seconds = starts, ends, max_seconds
        self.hits = self.misses = 0
        self.active = False
        self.started = 0.0
        self.cooldown = 0.0

    def update(self, observation, now=None):
        now = time.monotonic() if now is None else now
        if not observation.valid:
            self.hits = self.misses = 0
            if self.active:
                self.active = False
                return 'stop'
            return None
        if self.active and now - self.started > self.max_seconds:
            self.active = False
            self.cooldown = now + 10
            return 'stop'
        if now < self.cooldown:
            return None
        if observation.ad:
            self.hits += 1
            self.misses = 0
        else:
            self.misses += 1
            self.hits = 0
        if not self.active and self.hits >= self.starts:
            self.active, self.started = True, now
            return 'start'
        if self.active and self.misses >= self.ends:
            self.active = False
            return 'stop'
        return None


def classify(words):
    """words: OCR dictionaries in screen coordinates. Never click generic 'Skip'."""
    lines = {}
    for w in words:
        lines.setdefault((w.get('block_num', 0), w.get('par_num', 0), w.get('line_num', 0)), []).append(w)
    ad = False
    skip = None
    for line in lines.values():
        text = ' '.join(w['text'].lower().strip() if float(w.get('conf', 0)) >= 65 else '?' for w in line)
        if re.search(r'\b(skip ads?|advertisement|ads? remaining|ads? in \d|sponsored)\b', text):
            ad = True
        for a, b in zip(line, line[1:]):
            gap = b['left'] - (a['left'] + a['width'])
            aligned = abs(a['top'] - b['top']) <= max(a['height'], b['height']) / 2
            confident = min(float(a.get('conf', 0)), float(b.get('conf', 0))) >= 65
            adjacent = 0 <= gap <= max(a['height'], b['height']) * 1.5
            if confident and aligned and adjacent and a['text'].lower() == 'skip' and b['text'].lower().strip(' .:') in ('ad', 'ads'):
                left = min(a['left'], b['left'])
                right = max(a['left'] + a['width'], b['left'] + b['width'])
                top = min(a['top'], b['top'])
                bottom = max(a['top'] + a['height'], b['top'] + b['height'])
                skip = ((left + right)//2, (top + bottom)//2)
    return Observation(ad, skip)

class Library:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / 'state.json'
        self.data = {'films': [], 'cursor': 0, 'settings': {'rotation': 40, 'auto_skip': True, 'region': [0, 0, 640, 180]}}
        if self.path.exists():
            self.data.update(json.loads(self.path.read_text()))
        self.data.setdefault('queue', [])
        self.data.setdefault('active', None)
        self.data.setdefault('cycles', 0)
        self.data['settings'].setdefault('shuffle', False)

    def save(self):
        temp = self.path.with_suffix('.tmp')
        temp.write_text(json.dumps(self.data, indent=2))
        temp.replace(self.path)

    def add(self, path, title=None, credit='', source='', license='User supplied'):
        path = str(Path(path).resolve())
        if any(f['path'] == path for f in self.data['films']):
            return
        self.data['films'].append(dict(path=path, title=title or Path(path).stem, credit=credit,
                                       source=source, license=license, position=0, completed=False))
        self.save()

    def enqueue(self, paths):
        known = {f['path'] for f in self.data['films']}
        for path in paths:
            if path in known and path not in self.data['queue']:
                self.data['queue'].append(path)
        self.save()

    def complete(self, film):
        film['completed'], film['position'] = True, 0
        self.data['queue'] = [p for p in self.data['queue'] if p != film['path']]
        if self.data['active'] == film['path']: self.data['active'] = None
        self.save()

    def select(self, film):
        if film['completed']: film['completed'], film['position'] = False, 0
        self.data['active'] = film['path']
        self.save()
        return film

    def next_film(self):
        available = [f for f in self.data['films'] if Path(f['path']).is_file()]
        if not available: return None
        pending = [f for f in available if not f['completed']]
        if not pending:
            # One global cycle: never reset a short rotation window prematurely.
            for film in self.data['films']:
                film['completed'], film['position'] = False, 0
            self.data['active'] = None
            self.data['cycles'] += 1
            pending = available
        current = next((f for f in pending if f['path'] == self.data['active']), None)
        if current: return current
        by_path = {f['path']: f for f in pending}
        queued = [by_path[p] for p in self.data['queue'] if p in by_path]
        candidates = queued or pending
        film = random.choice(candidates) if self.data['settings']['shuffle'] else candidates[0]
        self.data['active'] = film['path']
        self.save()
        return film
