"""Archive coverage, reproducible descriptive research, evidence and release integrity."""
import collections,datetime as dt,hashlib,json,math,statistics,random
from pool_research import pool_probability
VERSION='10.3.1'
VERIFIED={'OFFICIAL_VERIFIED','CROSS_VERIFIED'}
def canonical_hash(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def coverage(rows):
    end=dt.date.today(); result=[]
    for year in range(2002,end.year+1):
        rs=[r for r in rows if r['day'].startswith(str(year))]
        statuses=collections.Counter(r['status'] for r in rs)
        # Published calendars may contain postponements; no fabricated exact historical denominator.
        dates=None
        if year>=2021:
            limit=min(dt.date(year,12,31),end)
            cursor=dt.date(year,1,1); dates=[]
            while cursor<=limit:
                if cursor.weekday() in (0,4) and (cursor<end or cursor.isoformat() in {r['day'] for r in rs}):dates.append(cursor.isoformat())
                cursor+=dt.timedelta(days=1)
        gaps=sorted(set(dates or [])-{r['day'] for r in rs}) if dates is not None else None
        result.append(dict(year=year,found=len(rs),verified=sum(statuses[k] for k in VERIFIED),single=statuses['SINGLE_SOURCE'],pending=statuses['PENDING_VERIFICATION'],conflicted=statuses['CONFLICTED'],expected_nominal=len(dates) if dates is not None else None,nominal_missing=len(gaps) if gaps is not None else None,nominal_coverage=(len(dates)-len(gaps))/len(dates) if dates else None,calendar_basis='Mon/Fri nominal; not verified cancellations' if dates is not None else 'Historical calendar not independently verified'))
    return result
def evidence(c):
    rows=[]
    for r in c.execute('SELECT * FROM observations ORDER BY day,id'):
        d={k:r[k] for k in ('day','number','nums','source','origin','valid','reason')}
        d['observation_sha256']=canonical_hash(d);d['ingested_at']=r['created'];rows.append(d)
    return rows
def release_guard(old,new):
    before={r['day']:r for r in old['draws']}; after={r['day']:r for r in new['draws']}
    if not set(before)<=set(after):raise ValueError('Live historical dates would disappear')
    for day,a in before.items():
        b=after[day]
        if a['status'] in VERIFIED and b['status'] not in VERIFIED:raise ValueError('Verified record downgrade '+day)
        if a['status']=='CONFLICTED' and b['status']!='CONFLICTED':raise ValueError('Unreviewed conflict removal '+day)
        if a['numbers'] and a['status']!='CONFLICTED' and b['numbers']!=a['numbers']:
            raise ValueError('Existing result changed; manual evidence review needed '+day)
    if new['pool']['summary']['size']!=37 or new['pool']['summary']['minimum']!=5 or new['pool']['summary']['maximum']!=41:raise ValueError('Pool changed')
    return True
def publish_decision(old,new,event):
    """Scheduled runs skip a release only when nothing users can see would change.
    The prediction ledger counts: a column recorded without an archive change must still go live."""
    def pred(state):
        p=state.get('predictions') or {}
        return (p.get('version'),p.get('chain_head'),p.get('record_count'))
    same=(old.get('archive',{}).get('sha256')==new.get('archive',{}).get('sha256')
          and old.get('release_version')==new.get('release_version')
          and old.get('draws')==new.get('draws')
          and pred(old)==pred(new))
    return not (event=='schedule' and same)
def analysis(rows,seed=20261217):
    rows=sorted(rows,key=lambda r:r['day'])
    h=[sum(5<=n<=41 for n in r['numbers']) for r in rows]
    n=len(h); mean=statistics.mean(h) if h else None
    digest=canonical_hash(rows)
    out=dict(id=canonical_hash([digest,'pool-mean-v1',seed]),version='pool-mean-v1',data_sha256=digest,seed=seed,n=n,mean=mean,expected=22*37/80,scope='descriptive only; no prediction or training',verified=sum(r['status'] in VERIFIED for r in rows),sources=sorted({s for r in rows for s in r.get('sources',[])}))
    if n<30:
        out.update(status='INSUFFICIENT_SAMPLE',bootstrap_95=None,lag1=None,entropy_bits=None,reference_p=None);return out
    rng=random.Random(seed)
    reps=sorted(statistics.mean(rng.choices(h,k=n)) for _ in range(1000))
    counts=collections.Counter(h); entropy=-sum((v/n)*math.log2(v/n) for v in counts.values())
    try: lag=statistics.correlation(h[:-1],h[1:])
    except statistics.StatisticsError:lag=None
    # One prespecified two-sided normal approximation to a fixed-pool null; not a selection-adjusted test.
    p=37/80; var=22*p*(1-p)*(80-22)/79; z=(mean-out['expected'])/math.sqrt(var/n)
    out.update(status='DESCRIPTIVE_UNVERIFIED' if out['verified']!=n else 'DESCRIPTIVE_VERIFIED',bootstrap_95=[reps[25],reps[974]],lag1=lag,entropy_bits=entropy,reference_p=math.erfc(abs(z)/math.sqrt(2)),limitations='IID assumptions; unknown source independence, archive completeness and pool selection bias. No evidence of predictive advantage.')
    return out
def research_memory(c,report):
    c.execute('CREATE TABLE IF NOT EXISTS research_memory(id TEXT PRIMARY KEY, body TEXT NOT NULL, created TEXT NOT NULL)')
    c.execute('INSERT OR IGNORE INTO research_memory VALUES(?,?,?)',(report['id'],json.dumps(report,sort_keys=True),dt.datetime.now(dt.timezone.utc).isoformat()))
    c.commit()
    return [json.loads(r[0]) for r in c.execute('SELECT body FROM research_memory ORDER BY created,id')]
def model_gate(rows):
    rs=sorted((r for r in rows if r['status'] in VERIFIED),key=lambda r:r['day']);n=len(rs)
    cut1=int(n*.6);cut2=int(n*.8)
    gaps=[(dt.date.fromisoformat(b['day'])-dt.date.fromisoformat(a['day'])).days for a,b in zip(rs,rs[1:])]
    reasons=[]
    if n<200:reasons.append('Fewer than 200 verified draws')
    if gaps and max(gaps)>30:reasons.append('Verified chronological gaps >30 days')
    if len({r['day'] for r in rs})!=n:reasons.append('Repeated target dates')
    reasons.append('Independent protocol and statistical power review required before training')
    return dict(verified=n,minimum=200,status='BLOCKED_INSUFFICIENT_VERIFIED_DATA' if n<200 else 'REVIEW_REQUIRED_NOT_TRAINED',trained=False,train=cut1,validation=cut2-cut1,final_test=n-cut2,largest_verified_gap_days=max(gaps,default=None),reasons=reasons)
