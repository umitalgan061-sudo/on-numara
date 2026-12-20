from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from engine import *
from exporter import export
from unified_data import initialize, snapshot
import argparse, threading, secrets
TOKEN=secrets.token_hex(24); LOCK=threading.Lock()
STATIC={'/manifest.webmanifest':('manifest.webmanifest','application/manifest+json; charset=utf-8'),'/icon.svg':('icon.svg','image/svg+xml'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/mc-worker.js':('mc-worker.js','text/javascript; charset=utf-8'),'/predict.js':('predict.js','text/javascript; charset=utf-8')}
PORT=8788
LAST={}
HEAVY={'/api/experiment':2.0,'/api/simulate':2.0,'/api/pool-simulate':2.0,'/api/import':2.0,'/api/backup':5.0}

def allowed_request(host,origin,port):
    """Only loopback clients of this port; blocks DNS rebinding and cross-site form posts."""
    hosts={f'127.0.0.1:{port}',f'localhost:{port}'}
    if host not in hosts:return False
    return origin is None or origin in {f'http://{h}' for h in hosts}

def rate_limited(path,now):
    gap=HEAVY.get(path)
    if gap is None:return False
    if now-LAST.get(path,0)<gap:return True
    LAST[path]=now;return False

class Handler(BaseHTTPRequestHandler):
    def send_data(self,data,ctype='application/json; charset=utf-8',code=200):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        path=self.path.split('?',1)[0]
        if not allowed_request(self.headers.get('Host'),None,PORT):return self.send_data({'error':'forbidden host'},code=403)
        if path in STATIC: return self.send_data((ROOT/'web'/STATIC[path][0]).read_bytes(),STATIC[path][1])
        if path in ('/','/index.html'): return self.send_data((ROOT/'index.html').read_text(encoding='utf8').replace('__TOKEN__',TOKEN).encode(),'text/html; charset=utf-8')
        if path=='/api/state':
            with connect() as c:
                self.send_data(snapshot(c,persist=True,include_logs=True))
        elif path=='/excel':
            with LOCK,connect() as c:
                p=ROOT/'data'/'On_Numara_Master_Database.xlsx'; export(c,p); self.send_data(p.read_bytes(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        else:self.send_data({'error':'not found'},code=404)
    def do_POST(self):
        if self.headers.get('X-Local-Token')!=TOKEN or not allowed_request(self.headers.get('Host'),self.headers.get('Origin'),PORT):return self.send_data({'error':'forbidden'},code=403)
        import time
        if rate_limited(self.path,time.monotonic()):return self.send_data({'error':'Çok sık istek; birkaç saniye sonra tekrar dene.'},code=429)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<=n<=20_000_000:raise ValueError('boyut sınırı')
            payload=json.loads(self.rfile.read(n) or b'{}')
            with LOCK,connect() as c:
                if self.path=='/api/sync': result=sync(c)
                elif self.path=='/api/import':result=import_csv(c,payload['csv'])
                elif self.path=='/api/simulate':result=simulate(int(payload.get('trials',100000)))
                elif self.path=='/api/pool-simulate':result=simulate_pool(int(payload.get('trials',100000)))
                elif self.path=='/api/experiment':result=experiment(c,payload['target'],secrets.randbits(63))
                elif self.path=='/api/backup':
                    p=ROOT/'data'/('backup-'+dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'.sqlite3');backup(c,p);result={'file':p.name}
                else:return self.send_data({'error':'not found'},code=404)
            self.send_data(result)
        except Exception as e:self.send_data({'error':str(e)},code=400)

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8788);p.add_argument('--sync',action='store_true'); p.add_argument('--archive-csv',type=pathlib.Path); a=p.parse_args()
    with connect() as c:
        initialize(c,a.archive_csv)
        if a.sync:
            print(sync(c));snapshot(c,persist=True);export(c,ROOT/'data'/'On_Numara_Master_Database.xlsx');return
        snapshot(c,persist=True)
    global PORT; PORT=a.port
    print(f'On Numara: http://127.0.0.1:{a.port}');ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
if __name__=='__main__':main()
