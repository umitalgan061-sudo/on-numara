"""Download the public Lotobak CSV into an isolated audit artifact; never promote to verified automatically."""
import sys,pathlib,tempfile,hashlib,json,urllib.request,csv,io,collections,time
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from engine import *
from exporter import export
from unified_data import initialize, snapshot
OUT=ROOT/'archive-audit'
MAX_BYTES=20_000_000
def fetch(url,attempts=3,wait=10,opener=urllib.request.urlopen,sleep=time.sleep):
    """Download with a few retries so one network hiccup does not cost a draw's record."""
    last=None
    for i in range(attempts):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'OnNumaraResearch/0.2 (historical archive audit)'})
            with opener(req,timeout=30) as response:
                raw=response.read(MAX_BYTES+1)
            if len(raw)>MAX_BYTES:raise ValueError('CSV too large')
            if not raw.strip():raise ValueError('empty archive download')
            return raw,i+1
        except ValueError as e:
            if 'too large' in str(e):raise
            last=e
        except Exception as e:
            last=e
        if i+1<attempts:sleep(wait*(i+1))
    raise last
def run():
    OUT.mkdir(exist_ok=True)
    report={'source':LOT,'license':'CC BY 4.0, Lotobak (lotobak.com.tr); upstream Milli Piyango Online / Sisal Şans','status':'FAILED','checked_at':NOW()}
    try:
        raw,report['attempts']=fetch(LOT)
        content=raw.decode('utf-8-sig')
        report['sha256']=hashlib.sha256(raw).hexdigest()
        parsed=list(csv.DictReader(io.StringIO(content)))
        report['source_rows']=len(parsed)
        if not parsed:raise ValueError('empty archive')
        with tempfile.TemporaryDirectory() as tmp:
            c=connect(pathlib.Path(tmp)/'archive.db')
            source_path=pathlib.Path(tmp)/'source.csv'; source_path.write_bytes(raw)
            archive=initialize(c,source_path); report['import']=archive['import']; report['historical']=archive['historical']
            report['dataset_sha256']=snapshot(c,archive,persist=True)['dataset_sha256']
            ds=draws(c); status=collections.Counter(r['status'] for r in ds)
            report.update(status='AUDITED_NOT_OFFICIALLY_VERIFIED',draws=len(ds),verified=len(eligible(c)),statuses=dict(status),first=ds[0]['day'],last=ds[-1]['day'])
            dates=collections.defaultdict(set)
            for r in c.execute('SELECT day,number FROM observations'):
                dates[(r['day'][:4],r['number'])].add(r['day'])
            report['duplicate_year_number']=[{'year':year,'number':n,'dates':sorted(days)} for (year,n),days in sorted(dates.items()) if len(days)>1]
            (OUT/'draws.json').write_text(json.dumps(ds,ensure_ascii=False,indent=2),encoding='utf8')
            export(c,OUT/'On_Numara_Master_Database.xlsx')
            c.close()
        (OUT/'source.csv').write_bytes(raw)
    except Exception as e:
        report['error']=str(e)
    finally:
        (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps(report,ensure_ascii=False))
    if report['status']=='FAILED':raise SystemExit(1)
if __name__=='__main__':run()
