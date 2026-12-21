"""Common dataset import, manifest and research snapshot for local and Hosting."""
import collections, hashlib, json, pathlib
from engine import (ROOT, LOT, NOW, seed, import_csv, draws, frequencies, probability,
                    backtest, research_state)
from archive_recovery import load_historical
from research_integrity import (VERSION, VERIFIED, canonical_hash, coverage,
                                analysis, model_gate, research_memory)
import datetime as _dt
import stats_engine, combination_engine, backtest_engine, ml_models, prediction_engine
_CACHE={}  # derived research results keyed by dataset hash; recomputed when data change

def initialize(c, archive_csv=None, include_historical=True):
    """Idempotent bundled ingestion; never delete existing observations or experiments."""
    raw=None
    if archive_csv is not None:
        path=pathlib.Path(archive_csv)
        if path.stat().st_size>20_000_000:
            raise ValueError('Archive exceeds size limit')
        raw=path.read_bytes()
        if len(raw)>20_000_000:
            raise ValueError('Archive exceeds size limit')
        # Validate before modifying the target database.
        import csv, io
        reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
        if not {'tarih','cekilis','sayilar'}<=set(reader.fieldnames or []):
            raise ValueError('Invalid archive header')
        if not any(True for _ in reader):
            raise ValueError('Empty archive')
    seed(c)
    archive={'mode':'local_bundled' if include_historical else 'seed_only',
             'source':None,'sha256':None}
    if include_historical:
        archive['historical']=load_historical(c)
    if raw is not None:
        result=import_csv(c,raw.decode('utf-8-sig'),source=LOT)
        if result['valid']<1:
            raise ValueError('Archive contained no structurally valid rows')
        archive.update(mode='expanded_single_source',source=LOT,
                       sha256=hashlib.sha256(raw).hexdigest(), **{'import':result})
    return archive

def manifest(rows):
    digest=canonical_hash(rows)
    return {'dataset_id':digest,'dataset_sha256':digest,'schema_version':1,
            'draw_count':len(rows),'statuses':dict(collections.Counter(r['status'] for r in rows)),
            'first':rows[0]['day'] if rows else None,'last':rows[-1]['day'] if rows else None}

def remember_dataset(c, info):
    c.execute('CREATE TABLE IF NOT EXISTS dataset_versions(id TEXT PRIMARY KEY, body TEXT NOT NULL, created TEXT NOT NULL)')
    c.execute('INSERT OR IGNORE INTO dataset_versions VALUES(?,?,?)',
              (info['dataset_id'],json.dumps(info,sort_keys=True),NOW()))
    c.commit()

def snapshot(c, archive=None, persist=False, include_logs=False):
    rows=draws(c)
    clean=[r for r in rows if r['status']!='CONFLICTED' and r['numbers']]
    verified=[r for r in rows if r['status'] in VERIFIED]
    info=manifest(rows)
    report=analysis(clean)
    if persist:
        remember_dataset(c,info)
        research_memory(c,report)
    cached=_CACHE.get(info['dataset_sha256'])
    if cached is None:
        stats=stats_engine.report(clean,'exploratory_unverified'); stats['verified_n']=len(verified)
        walk=backtest_engine.run(clean,'exploratory_unverified',info['dataset_sha256'])
        walk_verified=backtest_engine.run(verified,'verified',info['dataset_sha256']) if len(verified)>=31 else None
        _CACHE.clear(); _CACHE[info['dataset_sha256']]=cached=(stats,walk,walk_verified)
    stats,walk,walk_verified=cached
    predictions=prediction_engine.state(clean)  # ledger and next target change over time; replay is cached inside
    lab=ml_models.lab_state(rows)
    if persist:
        record_experiment(c,'stats',stats_engine.METHOD_VERSION,info['dataset_sha256'],{'scope':stats['scope']},
                          {'n':stats['n'],'chi_square':stats['chi_square'],'anomalies':len(stats['anomalies']['flagged'])})
        record_experiment(c,'walk_forward',backtest_engine.VERSION,info['dataset_sha256'],{'scope':walk['scope'],'configs':list(backtest_engine.CONFIGS)},
                          {'n':walk['n'],'tests':walk['tests'],'beats_uniform':walk['beats_uniform'],'conclusion':walk['conclusion']})
        retro=predictions['retrospective']
        record_experiment(c,'prediction_retro',prediction_engine.VERSION,info['dataset_sha256'],{'pool':retro['pool'],'targets':retro['targets']},
                          {m['method']:{'n':m['n'],'mean_hits':m['mean_hits'],'holm_p':m['holm_p']} for m in retro['summary']})
    return {'draws':rows,'verified':len(verified),'freq':frequencies(clean),
            'prob':[probability(k) for k in range(11)],'backtest':backtest(verified),
            'pool':research_state(clean),'logs':[dict(r) for r in c.execute(
            'SELECT created,event,detail FROM logs ORDER BY id DESC LIMIT 15')] if include_logs else [],
            'snapshot':info['last'],'archive':archive or {'mode':'local_database','source':None,'sha256':None},
            'release_version':VERSION,'coverage':coverage(rows),'research':report,
            'model_gate':model_gate(rows),'dataset_sha256':info['dataset_sha256'],'dataset':info,
            'stats':stats,'combinations':combination_engine.all_systems(),'walk_forward':walk,
            'walk_forward_verified':walk_verified,'predictions':predictions,'ai_lab':lab,'quality':quality(rows),
            'experiments':experiments(c),'generated_at':_dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()}

def ensure_registry(c):
    c.executescript('''CREATE TABLE IF NOT EXISTS experiment_registry(id TEXT PRIMARY KEY, kind TEXT NOT NULL, method_version TEXT NOT NULL,
        data_sha256 TEXT NOT NULL, params TEXT NOT NULL, result TEXT NOT NULL, created TEXT NOT NULL);
      CREATE TRIGGER IF NOT EXISTS experiment_registry_no_update BEFORE UPDATE ON experiment_registry BEGIN SELECT RAISE(ABORT,'immutable'); END;
      CREATE TRIGGER IF NOT EXISTS experiment_registry_no_delete BEFORE DELETE ON experiment_registry BEGIN SELECT RAISE(ABORT,'immutable'); END;''')

def record_experiment(c,kind,method_version,data_sha256,params,result):
    """Append-only research memory: same data, method and parameters give the same id."""
    ensure_registry(c)
    eid=canonical_hash([kind,method_version,data_sha256,params])
    c.execute('INSERT OR IGNORE INTO experiment_registry VALUES(?,?,?,?,?,?,?)',
              (eid,kind,method_version,data_sha256,json.dumps(params,sort_keys=True),json.dumps(result,sort_keys=True,ensure_ascii=False),NOW()))
    c.commit(); return eid

def experiments(c,limit=50):
    ensure_registry(c)
    return [dict(id=r[0],kind=r[1],method_version=r[2],data_sha256=r[3],params=json.loads(r[4]),result=json.loads(r[5]),created=r[6])
            for r in c.execute('SELECT id,kind,method_version,data_sha256,params,result,created FROM experiment_registry ORDER BY created DESC,id LIMIT ?',(limit,))]

def quality(rows):
    today=_dt.date.today(); valid=[r for r in rows if r['numbers']]
    latest=max((r['day'] for r in valid),default=None)
    year=str(today.year); have={r['day'] for r in rows}
    cursor=_dt.date(today.year,1,1); missing=[]
    # Today's draw is not missing until the day is over; the evening run adds it.
    while cursor<today:
        if cursor.weekday() in (0,4) and cursor.isoformat() not in have:missing.append(cursor.isoformat())
        cursor+=_dt.timedelta(days=1)
    bad=[r['day'] for r in valid if len(r['numbers'])!=22 or len(set(r['numbers']))!=22 or any(not 1<=x<=80 for x in r['numbers'])]
    return {'latest_draw':latest,'days_since_latest':(today-_dt.date.fromisoformat(latest)).days if latest else None,
            'structural_invalid':bad,'conflicted':[r['day'] for r in rows if r['status']=='CONFLICTED'],
            'current_year':int(year),'current_year_nominal_missing':missing,
            'notes':'Nominal Monday/Friday calendar; cancellations and holidays not verified.'}
