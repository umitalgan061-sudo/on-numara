from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from engine import *
from exporter import export
from unified_data import initialize, snapshot
import argparse, threading, secrets
TOKEN=secrets.token_hex(24); LOCK=threading.Lock()
STATIC={'/manifest.webmanifest':('manifest.webmanifest','application/manifest+json; charset=utf-8'),'/icon.svg':('icon.svg','image/svg+xml')}
class Handler(BaseHTTPRequestHandler):
    def send_data(self,data,ctype='application/json; charset=utf-8',code=200):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        path=self.path.split('?',1)[0]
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
        if self.headers.get('X-Local-Token')!=TOKEN:return self.send_data({'error':'forbidden'},code=403)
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
    print(f'On Numara: http://127.0.0.1:{a.port}');ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
if __name__=='__main__':main()
