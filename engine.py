"""On Numara research core. No wagers, no prediction advantage claims."""
import csv, io, json, math, random, sqlite3, hashlib, itertools, collections, datetime as dt, urllib.request, pathlib, os
ROOT=pathlib.Path(__file__).resolve().parent
DB=ROOT/'data'/'on_numara.sqlite3'
LOT='https://www.lotobak.com.tr/veri/indir/on-numara.csv'
RULE='https://www.millipiyangoonline.com/on-numara/kurallar'
ARCH='https://www.lotobak.com.tr/sonuclar/on-numara/arsiv/'
ALT='https://www.lotobil.com/On-Numara-Butun-Sonuc-Listesi'
NOW=lambda: dt.datetime.now(dt.timezone.utc).isoformat()
PRIZES=(0,6,7,8,9,10)
from pool_research import USER_COUPON_POOL, GLOBAL_RESEARCH_POOL, VERSION, valid_batch, sample_batch, diversity, research_state, simulate_pool
def connect(path=DB):
    c=sqlite3.connect(path); c.row_factory=sqlite3.Row
    c.executescript('''PRAGMA journal_mode=WAL; CREATE TABLE IF NOT EXISTS observations(id INTEGER PRIMARY KEY,day TEXT,number INTEGER,nums TEXT,source TEXT,origin TEXT,valid INTEGER,reason TEXT,created TEXT, UNIQUE(day,number,nums,source)); CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY, created TEXT,event TEXT,detail TEXT); CREATE TABLE IF NOT EXISTS experiments(id TEXT PRIMARY KEY, target TEXT,created TEXT,body TEXT, digest TEXT); CREATE TRIGGER IF NOT EXISTS experiment_no_update BEFORE UPDATE ON experiments BEGIN SELECT RAISE(ABORT,'immutable'); END; CREATE TRIGGER IF NOT EXISTS experiment_no_delete BEFORE DELETE ON experiments BEGIN SELECT RAISE(ABORT,'immutable'); END;''')
    c.create_function('valid_restricted_batch',1,lambda text: int(valid_experiment_json(text)))
    c.executescript("CREATE TRIGGER IF NOT EXISTS restricted_experiment_insert BEFORE INSERT ON experiments WHEN valid_restricted_batch(NEW.body)!=1 BEGIN SELECT RAISE(ABORT,'invalid restricted pool batch'); END;")
    return c

def valid_experiment_json(text):
    try:
        obj=json.loads(text);return obj.get('pool_version')==VERSION and valid_batch(obj.get('sets'))
    except (TypeError,ValueError,AttributeError):return False

def validate(nums,n=22):
    return len(nums)==n and all(type(x) is int and 1<=x<=80 for x in nums) and len(set(nums))==n

def log(c,event,detail):
    c.execute('INSERT INTO logs(created,event,detail) VALUES(?,?,?)',(NOW(),event,str(detail)))

def ingest(c,day,number,nums,source,origin):
    day=dt.date.fromisoformat(day).isoformat(); number=int(number)
    if number<1 or not source or not origin: raise ValueError('Geçersiz kimlik/kaynak')
    valid=validate(nums); reason='' if valid else '22 benzersiz 1–80 sayısı gerekli'
    c.execute('INSERT OR IGNORE INTO observations(day,number,nums,source,origin,valid,reason,created) VALUES(?,?,?,?,?,?,?,?)',(day,number,json.dumps(sorted(nums)),source,origin,int(valid),reason,NOW()))
    if not valid: log(c,'INVALID_OBSERVATION',f'{day}: {source}: {reason}')
    return valid

def draws(c):
    groups=collections.defaultdict(list)
    for r in c.execute('SELECT * FROM observations ORDER BY day,id'): groups[r['day']].append(dict(r))
    year_ids=collections.defaultdict(set)
    for day,rows in groups.items():
        for r in rows:year_ids[(day[:4],r['number'])].add(day)
    out=[]
    for day,rows in sorted(groups.items()):
        good=[r for r in rows if r['valid']]; versions={r['nums'] for r in good}; ids={r['number'] for r in rows}
        chosen=good[0] if good and len(versions)==1 and len(ids)==1 else None
        status='CONFLICTED' if len(versions)>1 or len(ids)>1 or any(len(year_ids[(day[:4],n)])>1 for n in ids) or any(not r['valid'] for r in rows) else 'OFFICIAL_VERIFIED' if any(r['origin']=='official_direct' for r in good) else 'CROSS_VERIFIED' if len({r['origin'] for r in good if r['origin'].startswith('independent:')})>=2 else 'PENDING_VERIFICATION' if len(good)>1 else 'SINGLE_SOURCE' if good else 'CONFLICTED'
        out.append(dict(day=day,number=rows[0]['number'] if len(ids)==1 else None,numbers=json.loads(chosen['nums']) if chosen and status!='CONFLICTED' else [],status=status,sources=list(dict.fromkeys(r['source'] for r in rows)),observations=len(rows)))
    return out

def eligible(c): return [r for r in draws(c) if r['status'] in ('OFFICIAL_VERIFIED','CROSS_VERIFIED')]
def descriptive(c): return [r for r in draws(c) if r['status']!='CONFLICTED' and r['numbers']]
def seed(c):
    with (ROOT/'data'/'seed.json').open(encoding='utf8') as f: rows=json.load(f)
    for r in rows: ingest(c,**r)
    c.commit()

def import_csv(c,text,source=LOT):
    reader=csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    if not {'tarih','cekilis','sayilar'}<=set(reader.fieldnames or []): raise ValueError('Beklenen On Numara CSV başlıkları yok')
    valid=bad=0
    for r in reader:
        try:
            nums=[int(x) for x in r['sayilar'].split()]
            ok=ingest(c,r['tarih'],r['cekilis'],nums,r.get('lotobak_url') or source,'lotobak_derived'); valid+=ok; bad+=not ok
        except (ValueError,TypeError,AttributeError) as e: bad+=1; log(c,'CSV_ROW_ERROR',str(e))
    log(c,'CSV_IMPORT',f'{valid} valid; {bad} rejected'); c.commit(); return {'valid':valid,'rejected':bad}

def sync(c):
    last=c.execute("SELECT created FROM logs WHERE event='SYNC_ATTEMPT' ORDER BY id DESC LIMIT 1").fetchone()
    if last and (dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(last[0])).total_seconds()<3600: return {'status':'rate_limited'}
    log(c,'SYNC_ATTEMPT',LOT); c.commit()
    try:
        req=urllib.request.Request(LOT,headers={'User-Agent':'OnNumaraResearch/0.1 (local research application)'})
        with urllib.request.urlopen(req,timeout=15) as f:
            raw=f.read(20_000_001)
        if len(raw)>20_000_000: raise ValueError('Dosya çok büyük')
        return import_csv(c,raw.decode('utf-8-sig'))
    except Exception as e: log(c,'SYNC_ERROR',str(e)); c.commit(); return {'status':'failed','error':str(e)}

def probability(k): return math.comb(22,k)*math.comb(58,10-k)/math.comb(80,10) if 0<=k<=10 else 0

def frequencies(rows):
    count=collections.Counter(n for r in rows for n in r['numbers']); total=len(rows)
    return [dict(number=n,count=count[n],rate=count[n]/total if total else None,last=next((r['day'] for r in reversed(rows) if n in r['numbers']),None)) for n in range(1,81)]

def sample_sets(seed_value):
    return sample_batch(seed_value)

def simulate(trials=100000,seed_value=20261217):
    if not 1<=trials<=1000000: raise ValueError('1–1.000.000 deneme')
    rng=random.Random(seed_value); hist=[0]*11
    for _ in range(trials): hist[sum(5<=x<=14 for x in rng.sample(GLOBAL_RESEARCH_POOL,22))]+=1
    return [dict(k=k,count=v,observed=v/trials,theory=probability(k)) for k,v in enumerate(hist)]

def backtest(rows,min_train=20):
    # Walk-forward only. Inputs must have independent/official verification.
    rows=sorted((r for r in rows if r.get('status') in ('OFFICIAL_VERIFIED','CROSS_VERIFIED') and validate(r['numbers'])),key=lambda r:r['day'])
    rng=random.Random(42); scores={'uniform':[],'frequency':[]}; brier={'uniform':[],'frequency':[]}
    for i in range(min_train,len(rows)):
        prev=rows[:i]; target=set(rows[i]['numbers']); counts=collections.Counter(n for r in prev for n in r['numbers'])
        probs=[(counts[n]+22/80*20)/(i+20) for n in GLOBAL_RESEARCH_POOL]
        for name,p in [('uniform',[22/80]*80),('frequency',probs)]:
            brier[name].append(sum((p[n-1]-(n in target))**2 for n in USER_COUPON_POOL)/37)
            if name=='uniform':batch=sample_sets(rng.getrandbits(64))
            else:
                # Experimental weighted random sampling without replacement. No proven edge.
                batch=[];seen=set()
                while len(batch)<10:
                    keys=[(rng.random()**(1/p[n-1]),n) for n in USER_COUPON_POOL]
                    s=tuple(sorted(n for _,n in sorted(keys,reverse=True)[:10]))
                    if s not in seen:seen.add(s);batch.append(list(s))
            if not valid_batch(batch):raise ValueError('invalid backtest batch')
            scores[name].extend(len(set(s)&target) for s in batch)
    return [dict(method=m,n=len(brier[m]),columns=len(v),mean_hits=sum(v)/len(v) if v else None,brier=sum(brier[m])/len(v) if v else None,histogram=[v.count(k) for k in range(11)]) for m,v in scores.items()]

def experiment(c,target,seed_value):
    day=dt.date.fromisoformat(target)
    if day<=dt.date.today(): raise ValueError('Hedef gelecek tarih olmalı')
    for old in c.execute('SELECT body FROM experiments WHERE target=? ORDER BY created',(target,)):
        if valid_experiment_json(old[0]):return json.loads(old[0])
    rows=eligible(c); body={'target':target,'seed':seed_value,'created':NOW(),'method':'uniform restricted pool reference, no predictive edge','pool_version':VERSION,'sets':sample_sets(seed_value),'verified_input_count':len(rows)}
    if not valid_batch(body['sets']):raise ValueError('invalid restricted pool batch')
    body['diversity']=diversity(body['sets'])
    payload=json.dumps(body,sort_keys=True); digest=hashlib.sha256(payload.encode()).hexdigest()
    c.execute('INSERT INTO experiments VALUES(?,?,?,?,?)',(digest,target,body['created'],payload,digest)); c.commit(); return body

def backup(c,path):
    dest=sqlite3.connect(path)
    try: c.backup(dest)
    finally: dest.close()
