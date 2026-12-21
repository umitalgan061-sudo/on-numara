"""Record the next draw's prediction columns in the append-only ledger (run in CI before the build).

Normally the rows come from the freshly downloaded public CSV. If that source is unreachable,
--state-url points at the last published archive copy (the live site's state.json) so the
columns are still recorded before the cutoff; the build and deploy are skipped in that case.
"""
import sys, json, pathlib, tempfile, argparse, datetime as dt, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from engine import connect, draws
from unified_data import initialize, manifest
import prediction_engine as pe

parser = argparse.ArgumentParser()
parser.add_argument('--archive-csv', type=pathlib.Path)
parser.add_argument('--state-url', help='fallback: published state.json (https or file URL)')
parser.add_argument('--ledger', type=pathlib.Path, default=pe.LEDGER)
parser.add_argument('--now', help='ISO time, for tests only')
args = parser.parse_args()
now = dt.datetime.fromisoformat(args.now) if args.now else dt.datetime.now(dt.timezone.utc)
source = 'csv'
if args.state_url and not (args.archive_csv and args.archive_csv.exists()):
    if not args.state_url.startswith(('https://on-numara.web.app/', 'file://')):
        raise SystemExit('Fallback must be the On Numara site or a local file')
    with urllib.request.urlopen(args.state_url, timeout=30) as r:
        raw = r.read(30_000_001)
    if len(raw) > 30_000_000:
        raise SystemExit('state.json too large')
    rows = [r for r in json.loads(raw).get('draws', []) if r.get('status') != 'CONFLICTED' and r.get('numbers')]
    if len(rows) < 100:
        raise SystemExit('Fallback archive too small to record predictions')
    source = 'state.json'
else:
    with tempfile.TemporaryDirectory() as tmp:
        c = connect(pathlib.Path(tmp) / 'p.sqlite3')
        initialize(c, args.archive_csv, include_historical=args.archive_csv is not None)
        rows = [r for r in draws(c) if r['status'] != 'CONFLICTED' and r['numbers']]
        c.close()
ledger = pe.load_ledger(args.ledger)
added = pe.append_for_next(ledger, rows, now, manifest(sorted(rows, key=lambda r: r['day']))['dataset_sha256'])
if added:
    args.ledger.parent.mkdir(parents=True, exist_ok=True)
    args.ledger.write_text(json.dumps(ledger, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f"Recorded {len(added)} columns for {added[0]['target_day']} from {source} (chain head {added[-1]['id'][:12]})")
else:
    print(f'No new prediction needed; ledger unchanged ({source})')
