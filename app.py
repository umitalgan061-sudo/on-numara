from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from engine import *
from exporter import export
from research_integrity import coverage,analysis,model_gate,VERSION as RELEASE_VERSION
import argparse, threading, secrets
TOKEN=secrets.token_hex(24); LOCK=threading.Lock()
class Handler(BaseHTTPRequestHandler):
    def send_data(self,data,ctype='application/json; charset=utf-8',code=200):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        if self.path=='/': return self.send_data((ROOT/'index.html').read_text(encoding='utf8').replace('__TOKEN__',TOKEN).encode(),'text/html; charset=utf-8')
        if self.path=='/api/state':
            with connect() as c:
                ds=draws(c); self.send_data({'draws':ds,'verified':len(eligible(c)),'freq':frequencies(descriptive(c)),'prob':[probability(k) for k in range(11)],'backtest':backtest(eligible(c)),'pool':research_state(descriptive(c)),'coverage':coverage(ds),'research':analysis(descriptive(c)),'model_gate':model_gate(ds),'release_version':RELEASE_VERSION,'logs':[dict(r) for r in c.execute('SELECT created,event,detail FROM logs ORDER BY id DESC LIMIT 15')]})
        elif self.path=='/excel':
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
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8788);p.add_argument('--sync',action='store_true'); a=p.parse_args()
    with connect() as c:
        seed(c)
        if a.sync: print(sync(c));export(c,ROOT/'data'/'On_Numara_Master_Database.xlsx');return
    print(f'On Numara: http://127.0.0.1:{a.port}');ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
if __name__=='__main__':main()
