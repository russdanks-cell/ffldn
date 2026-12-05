"""ntfy-compatible stand-in relay for tests: POST /topic, GET /topic/json?poll=1&since=, GET /topic/sse?since=.
Also serves the quiz folder. Usage: python3 relay.py PORT QUIZDIR"""
import json, sys, time, threading, os, random, string
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

PORT = int(sys.argv[1]); ROOT = sys.argv[2]
LOG = {}; COND = threading.Condition(); N = [0]

def rid(): return ''.join(random.choices(string.ascii_letters + string.digits, k=12))

class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', '*')
    def do_OPTIONS(self):
        self.send_response(204); self.cors(); self.send_header('Content-Length', '0'); self.end_headers()
    def do_HEAD(self): self.do_GET()
    def do_POST(self):
        topic = urlparse(self.path).path.strip('/')
        body = self.rfile.read(int(self.headers.get('Content-Length', 0))).decode()
        with COND:
            N[0] += 1
            m = {'id': 'm%06d' % N[0], 'time': int(time.time()), 'event': 'message', 'topic': topic, 'message': body}
            LOG.setdefault(topic, []).append(m); COND.notify_all()
        out = json.dumps(m).encode()
        self.send_response(200); self.cors(); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(out))); self.end_headers(); self.wfile.write(out)
    def since(self, topic, s):
        L = LOG.get(topic, [])
        if s in (None, '', 'all'): return list(L)
        ids = [m['id'] for m in L]
        return L[ids.index(s) + 1:] if s in ids else list(L)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query); parts = u.path.strip('/').split('/')
        if len(parts) == 2 and parts[1] in ('json', 'sse'):
            topic, kind = parts
            s = q.get('since', ['all'])[0]
            if kind == 'json':
                data = ''.join(json.dumps(m) + '\n' for m in self.since(topic, s)).encode()
                self.send_response(200); self.cors(); self.send_header('Content-Type', 'application/x-ndjson'); self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data); return
            self.send_response(200); self.cors(); self.send_header('Content-Type', 'text/event-stream'); self.send_header('Cache-Control', 'no-cache'); self.send_header('Connection', 'close'); self.end_headers()
            last = s
            try:
                self.wfile.write(b'event: open\ndata: {}\n\n'); self.wfile.flush()
                while True:
                    with COND:
                        new = self.since(topic, last)
                        if not new: COND.wait(timeout=10)
                        new = self.since(topic, last)
                    if not new:
                        self.wfile.write(b'event: keepalive\ndata: {}\n\n'); self.wfile.flush(); continue
                    for m in new:
                        self.wfile.write(('data: ' + json.dumps(m) + '\n\n').encode()); last = m['id']
                    self.wfile.flush()
            except Exception: return
        # static
        p = u.path.lstrip('/') or 'index.html'
        fp = os.path.join(ROOT, p)
        if os.path.isfile(fp):
            data = open(fp, 'rb').read()
            ct = 'text/html' if fp.endswith('.html') else 'audio/mpeg' if fp.endswith('.mp3') else 'application/octet-stream'
            self.send_response(200); self.cors(); self.send_header('Content-Type', ct); self.send_header('Content-Length', str(len(data))); self.end_headers()
            if self.command != 'HEAD': self.wfile.write(data)
        else:
            self.send_response(404); self.cors(); self.send_header('Content-Length', '0'); self.end_headers()

class S(ThreadingHTTPServer): daemon_threads = True
S(('127.0.0.1', PORT), H).serve_forever()
