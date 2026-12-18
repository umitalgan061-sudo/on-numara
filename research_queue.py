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

def run(root, budget=1, recover=recover_year):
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
        return _run_locked(root, budget, recover)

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

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', default='archive-audit/persistent')
    parser.add_argument('--budget', type=int, choices=range(1, 4), default=1)
    args = parser.parse_args()
    print(json.dumps(run(args.root, args.budget), ensure_ascii=False))
