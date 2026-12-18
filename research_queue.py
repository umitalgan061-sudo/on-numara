"""Persistent review-only historical research queue; never promotes evidence."""
import argparse
import datetime as dt
import json
import pathlib
import os
from archive_recovery import recover_year

def save(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True)+'\n', encoding='utf8')
    tmp.replace(path)

def run(root, budget=1, recover=recover_year, monthly=False):
    root = pathlib.Path(root)
    root.mkdir(parents=True, exist_ok=True)
    lock = root/'queue.lock'
    # Keep the inode stable; the OS releases the lock even on process death.
    with lock.open('a+b') as handle:
        if os.name == 'nt':
            import msvcrt
            handle.seek(0, 2)
            if handle.tell() == 0:
                handle.write(b'0')
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return _run_monthly(root, budget, recover) if monthly else _run_locked(root, budget, recover)

def _run_locked(root, budget, recover):
    root = pathlib.Path(root)
    root.mkdir(parents=True, exist_ok=True)
    path = root/'queue.json'
    state = json.loads(path.read_text(encoding='utf8')) if path.exists() else {
        'schema': 1, 'years': {str(y): {'status': 'PENDING', 'attempts': 0} for y in range(2003, 2013)}}
    if state['schema'] != 1:
        raise ValueError('Unknown queue schema')
    for task in state['years'].values():
        if task['status'] == 'RUNNING':
            task.update(status='PARTIAL', attempts=max(0, task['attempts']-1), error='Interrupted previous run')
    save(path, state)
    candidates = sorted(state['years'].items(), key=lambda x: (x[1]['attempts'], x[0]))
    for year, task in candidates:
        if budget <= 0:
            break
        if task['status'] in ('COLLECTED', 'BLOCKED', 'COMPLETED') or task['attempts'] >= 3:
            continue
        budget -= 1
        task.update(status='RUNNING', attempts=task['attempts']+1)
        save(path, state)
        try:
            report = recover(int(year), root/year)
            count = report['months_collected']
            task.update(status='COLLECTED' if count == report['months_attempted'] and count else 'PARTIAL' if count else 'FAILED',
                        records=report['collected'], months_collected=count)
            task.pop('error', None)
        except PermissionError as exc:
            task.update(status='BLOCKED', error=str(exc))
        except Exception as exc:
            task.update(status='FAILED', error=str(exc))
        task['updated_at'] = dt.datetime.now(dt.timezone.utc).isoformat()
        save(path, state)
    return state

def _run_monthly(root, budget, recover):
    path = root/'monthly.json'
    state = json.loads(path.read_text(encoding='utf8')) if path.exists() else {'schema': 1, 'tasks': {}}
    if state['schema'] != 1:
        raise ValueError('Unknown monthly schema')
    for year in range(2003, 2021):
        for month in range(1, 12 if year == 2012 else 13):
            key = f'{year}-{month:02}'
            state['tasks'].setdefault(key, {'year': year, 'month': month, 'attempts': 0,
                'source': 'lotobak' if year <= 2012 else None,
                'status': 'PENDING' if year <= 2012 else 'BLOCKED',
                'reason': None if year <= 2012 else 'Source discovery required'})
    now = dt.datetime.now(dt.timezone.utc)
    for task in state['tasks'].values():
        if task['status'] == 'RUNNING':
            task.update(status='PARTIAL', attempts=max(0, task['attempts']-1))
    save(path, state)
    for key, task in sorted(state['tasks'].items(), key=lambda x: (x[1]['attempts'], x[0])):
        if budget <= 0:
            break
        if task['status'] not in ('PENDING', 'PARTIAL', 'FAILED'):
            continue
        if task.get('next_at', '') > now.isoformat():
            continue
        budget -= 1
        task.update(status='RUNNING', attempts=task['attempts']+1)
        save(path, state)
        try:
            report = recover(task['year'], root/str(task['year']), month_only=task['month'])
            item = report['months'][0]
            task.update(status=item['status'], records=report['collected'], reason=item.get('error'))
        except PermissionError as exc:
            task.update(status='BLOCKED', reason=str(exc))
        except Exception as exc:
            task.update(status='FAILED', reason=str(exc))
        if task['status'] == 'FAILED':
            task['next_at'] = (now + dt.timedelta(hours=min(168, 2**min(task['attempts'], 8)))).isoformat()
        task['updated_at'] = dt.datetime.now(dt.timezone.utc).isoformat()
        save(path, state)
    return state

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', default='archive-audit/persistent')
    parser.add_argument('--budget', type=int, choices=range(1, 4), default=1)
    parser.add_argument('--monthly', action='store_true')
    args = parser.parse_args()
    print(json.dumps(run(args.root, args.budget, monthly=args.monthly), ensure_ascii=False))
