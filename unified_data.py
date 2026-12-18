"""Common dataset import, manifest and research snapshot for local and Hosting."""
import collections, hashlib, json, pathlib
from engine import (ROOT, LOT, NOW, seed, import_csv, draws, frequencies, probability,
                    backtest, research_state)
from archive_recovery import load_historical
from research_integrity import (VERSION, VERIFIED, canonical_hash, coverage,
                                analysis, model_gate, research_memory)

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
    return {'draws':rows,'verified':len(verified),'freq':frequencies(clean),
            'prob':[probability(k) for k in range(11)],'backtest':backtest(verified),
            'pool':research_state(clean),'logs':[dict(r) for r in c.execute(
            'SELECT created,event,detail FROM logs ORDER BY id DESC LIMIT 15')] if include_logs else [],
            'snapshot':info['last'],'archive':archive or {'mode':'local_database','source':None,'sha256':None},
            'release_version':VERSION,'coverage':coverage(rows),'research':report,
            'model_gate':model_gate(rows),'dataset_sha256':info['dataset_sha256'],'dataset':info}
