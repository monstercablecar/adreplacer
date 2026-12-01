"""Authenticated, loopback-only browser bridge. No URLs, history or arbitrary file API."""
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

EXTENSION_ORIGIN = re.compile(r'(?:chrome-extension://[a-p]{32}|moz-extension://[a-fA-F0-9-]{36})')
TTL = 3.0

class BridgeState:
    def __init__(self, directory, clock=time.monotonic):
        self.lock = threading.RLock()
        self.clock = clock
        from .install import private_directory, reject_links
        directory = private_directory(directory)
        token_path = directory / 'bridge-token'
        reject_links(token_path)
        if token_path.exists() and hasattr(os,'getuid') and token_path.stat().st_uid != os.getuid():
            raise ValueError('Pairing token belongs to another user')
        if not token_path.exists():
            fd = os.open(token_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, 'w') as f: f.write(secrets.token_urlsafe(32))
        if os.name != 'nt': token_path.chmod(0o600)
        self.token = token_path.read_text().strip()
        self.origins_path = directory / 'bridge-origins.json'
        reject_links(self.origins_path)
        self.origins = set(json.loads(self.origins_path.read_text())) if self.origins_path.exists() else set()
        self.enabled = True
        self.auto_skip = True
        self.lease = None
        self.port = 38765

    def pair(self, origin):
        if not isinstance(origin,str) or not EXTENSION_ORIGIN.fullmatch(origin): raise ValueError('Invalid extension origin')
        with self.lock:
            self.origins.add(origin)
            from .install import atomic_file
            atomic_file(self.origins_path,json.dumps(sorted(self.origins)).encode())
        return {'paired':True}

    def current(self):
        with self.lock:
            if self.lease and self.clock()-self.lease['beat'] > TTL:
                self.lease=None
            return dict(self.lease) if self.lease else None

    def disarm(self):
        with self.lock: self.enabled=False; self.lease=None

    def claim(self, owner):
        if not isinstance(owner,str) or not re.fullmatch(r'[A-Za-z0-9:_-]{16,180}',owner): raise ValueError('Invalid owner')
        with self.lock:
            current=self.current()
            if not self.enabled: return {'enabled':False}
            if current and current['owner'] != owner: return {'busy':True,'enabled':True}
            if not current:
                self.lease=dict(id=secrets.token_urlsafe(24),owner=owner,beat=self.clock(),ready_at=0,
                                film='',cap='',path=None,title='',credit='',position=0,playing=False)
            return self.snapshot(self.lease['id'])

    def require(self, lease_id):
        current=self.current()
        if not current or not isinstance(lease_id,str) or not hmac.compare_digest(current['id'],lease_id):
            raise ValueError('Lease expired')
        return self.lease

    def beat(self, lease_id, ready_film=None):
        with self.lock:
            lease=self.require(lease_id); lease['beat']=self.clock()
            # Renderer heartbeat must name the current film capability generation.
            if ready_film and ready_film == lease['film']:
                lease['ready_at']=self.clock()
            else:
                lease['ready_at']=0
            return self.snapshot(lease_id)

    def release(self, lease_id):
        with self.lock:
            self.require(lease_id); self.lease=None
            return {'released':True}

    def prepare(self, lease_id, film):
        with self.lock:
            lease=self.require(lease_id)
            lease.update(film=secrets.token_urlsafe(18),cap=secrets.token_urlsafe(24),path=Path(film['path']),
                         title=film['title'],credit=film['credit']+' · '+film['license']+'\n'+film['source'],
                         position=film['position']/1000,ready_at=0,playing=False)

    def publish(self, lease_id, position, playing):
        with self.lock:
            lease=self.require(lease_id);lease.update(position=position/1000,playing=playing)

    def snapshot(self, lease_id):
        with self.lock:
            lease=self.require(lease_id)
            return dict(enabled=self.enabled,lease=lease['id'],film=lease['film'],title=lease['title'],credit=lease['credit'],
                        position=lease['position'],playing=lease['playing'],auto_skip=self.auto_skip,
                        media=f"http://127.0.0.1:{self.port}/media/{lease['cap']}" if lease['cap'] else None)

    def media_path(self, cap):
        with self.lock:
            lease=self.current()
            if not lease or not cap or not hmac.compare_digest(lease['cap'],cap): return None
            return lease['path']


def parse_range(value,size):
    if not value: return 0,size-1,False
    m=re.fullmatch(r'bytes=(\d*)-(\d*)',value)
    if not m or not any(m.groups()): raise ValueError('Invalid range')
    a,b=m.groups()
    if not a:
        count=int(b)
        if count<=0: raise ValueError('Invalid suffix')
        start,end=max(0,size-count),size-1
    else:
        start,end=int(a),min(int(b),size-1) if b else size-1
    if start>=size or start>end: raise ValueError('Unsatisfiable range')
    return start,end,True

class Server(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=False
    def __init__(self,state,port=38765):
        self.state=state;self.slots=threading.BoundedSemaphore(16)
        super().__init__(('127.0.0.1',port),Handler)
        state.port=self.server_port
    def process_request(self,request,address):
        if not self.slots.acquire(False): request.close();return
        try: super().process_request(request,address)
        except Exception: self.slots.release();raise
    def process_request_thread(self,request,address):
        try: super().process_request_thread(request,address)
        finally: self.slots.release()

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.0'
    def setup(self):
        self.request.settimeout(3)
        super().setup()
    def log_message(self,*args): pass  # Never log capability paths or pairing secrets.
    def check(self,pair=False):
        state=self.server.state
        if self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}': return False
        origin=self.headers.get('Origin')
        if origin and origin not in state.origins:
            if not pair or not EXTENSION_ORIGIN.fullmatch(origin): return False
        return True
    def authenticated(self):
        return hmac.compare_digest(self.headers.get('Authorization',''), 'Bearer '+self.server.state.token)
    def send_json(self,status,data):
        body=json.dumps(data).encode()
        self.send_response(status);self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)))
        self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(body)
    def do_POST(self):
        if not self.check(pair=self.path=='/pair') or not self.authenticated():
            self.send_json(403,{'error':'Forbidden'});return
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=2048 or self.headers.get('Content-Type')!='application/json': raise ValueError('Invalid request')
            data=json.loads(self.rfile.read(length))
            if not isinstance(data,dict): raise ValueError('Expected object')
            state=self.server.state
            if self.path=='/pair':
                if self.headers.get('Origin') and self.headers['Origin']!=data.get('origin'): raise ValueError('Origin mismatch')
                result=state.pair(data.get('origin'))
            elif self.path=='/claim': result=state.claim(data.get('owner'))
            elif self.path=='/beat': result=state.beat(data.get('lease'),data.get('ready_film'))
            elif self.path=='/state': result=state.snapshot(data.get('lease'))
            elif self.path=='/release': result=state.release(data.get('lease'))
            else: self.send_json(404,{'error':'Unknown command'});return
            self.send_json(200,result)
        except (ValueError,TypeError,KeyError,OverflowError): self.send_json(409,{'error':'Invalid or expired request'})
        except (OSError,TimeoutError): return
    def do_GET(self):
        if not self.check(): self.send_json(403,{'error':'Forbidden'});return
        m=re.fullmatch(r'/media/([A-Za-z0-9_-]{32})',self.path)
        path=self.server.state.media_path(m[1]) if m else None
        if path is None: self.send_json(404,{'error':'Not available'});return
        try:
            with path.open('rb') as f:
                size=os.fstat(f.fileno()).st_size
                try: start,end,partial=parse_range(self.headers.get('Range'),size)
                except ValueError:
                    self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers();return
                self.send_response(206 if partial else 200)
                self.send_header('Content-Type','video/mp4' if path.suffix.lower() in ('.mp4','.m4v') else 'video/webm')
                self.send_header('Content-Length',str(end-start+1));self.send_header('Accept-Ranges','bytes')
                self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer')
                if partial:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
                self.end_headers();f.seek(start);remaining=end-start+1
                while remaining and self.server.state.media_path(m[1]) is not None:
                    chunk=f.read(min(256*1024,remaining))
                    if not chunk:break
                    self.wfile.write(chunk);remaining-=len(chunk)
        except (OSError,TimeoutError):return

def serve(state,port=38765):
    server=Server(state,port)
    thread=threading.Thread(target=server.serve_forever,daemon=True,name='browser-bridge');thread.start()
    return server
