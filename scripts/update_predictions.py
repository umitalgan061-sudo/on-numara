"""Record the next draw's prediction columns in the append-only ledger (run in CI before the build)."""
import sys, json, pathlib, tempfile, argparse, datetime as dt
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from engine import connect, draws
from unified_data import initialize, manifest
import prediction_engine as pe

parser = argparse.ArgumentParser()
parser.add_argument('--archive-csv', type=pathlib.Path)
parser.add_argument('--ledger', type=pathlib.Path, default=pe.LEDGER)
parser.add_argument('--now', help='ISO time, for tests only')
args = parser.parse_args()
now = dt.datetime.fromisoformat(args.now) if args.now else dt.datetime.now(dt.timezone.utc)
with tempfile.TemporaryDirectory() as tmp:
    c = connect(pathlib.Path(tmp) / 'p.sqlite3')
    initialize(c, args.archive_csv, include_historical=args.archive_csv is not None)
    rows = [r for r in draws(c) if r['status'] != 'CONFLICTED' and r['numbers']]
    c.close()
ledger = pe.load_ledger(args.ledger)
added = pe.append_for_next(ledger, rows, now, manifest(rows)['dataset_sha256'])
if added:
    args.ledger.parent.mkdir(parents=True, exist_ok=True)
    args.ledger.write_text(json.dumps(ledger, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f"Recorded {len(added)} columns for {added[0]['target_day']} (chain head {added[-1]['id'][:12]})")
else:
    print('No new prediction needed; ledger unchanged')
