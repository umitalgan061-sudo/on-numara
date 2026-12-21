"""Fail if data/predictions.json is not a pure append to an earlier version of itself.

Usage: python scripts/check_ledger.py [--base REF ...] [--base-file PATH]
Each REF is tried with `git show REF:data/predictions.json`; refs that do not exist are skipped.
"""
import sys, json, pathlib, argparse, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import prediction_engine as pe

def base_from_git(ref, path='data/predictions.json'):
    try:
        out = subprocess.run(['git', 'show', f'{ref}:{path}'], cwd=ROOT, capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return json.loads(out.stdout.decode('utf-8'))

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', type=pathlib.Path, default=pe.LEDGER)
    ap.add_argument('--base', action='append', default=[])
    ap.add_argument('--base-file', type=pathlib.Path)
    a = ap.parse_args(argv)
    new = json.loads(a.ledger.read_text(encoding='utf-8'))
    pe.verify_chain(new)
    bases = []
    if a.base_file:
        bases.append((str(a.base_file), json.loads(a.base_file.read_text(encoding='utf-8'))))
    for ref in a.base:
        old = base_from_git(ref)
        if old is not None:
            bases.append((ref, old))
        else:
            print(f'{ref}: no earlier ledger, skipped')
    for name, old in bases:
        added = pe.check_append_only(old, new)
        print(f'{name}: ledger is append-only (+{added} records)')
    print(f"Ledger chain verified: {len(new.get('records', []))} records")
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except ValueError as e:
        print('Ledger check FAILED: ' + str(e)); sys.exit(1)
