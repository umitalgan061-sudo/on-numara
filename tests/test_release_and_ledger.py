"""10.2: release decision, append-only ledger guard and download retries."""
import copy, datetime as dt, importlib.util, json, pathlib, subprocess, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import prediction_engine as pe
from research_integrity import publish_decision
from tests.test_predictions import synthetic

UTC = dt.timezone.utc

def ledger_with(days):
    rows = synthetic(); led = {'version': pe.VERSION, 'records': []}
    for d in days:
        now = dt.datetime.fromisoformat(d + 'T06:00:00+00:00')
        pe.append_for_next(led, [r for r in rows if r['day'] < d], now, 'x' * 64)
    return led

class PublishDecision(unittest.TestCase):
    def state(self, head='a', count=5, draws=None):
        return {'archive': {'sha256': 's'}, 'release_version': '10.2.0', 'draws': draws or [{'day': '2026-12-18'}],
                'predictions': {'version': 'tahmin-v1', 'chain_head': head, 'record_count': count}}

    def test_identical_scheduled_snapshot_is_skipped(self):
        self.assertFalse(publish_decision(self.state(), self.state(), 'schedule'))

    def test_new_ledger_record_is_published_even_without_archive_change(self):
        self.assertTrue(publish_decision(self.state(), self.state(head='b', count=10), 'schedule'))

    def test_new_draw_and_manual_runs_publish(self):
        self.assertTrue(publish_decision(self.state(), self.state(draws=[{'day': '2026-12-18'}, {'day': '2026-12-21'}]), 'schedule'))
        self.assertTrue(publish_decision(self.state(), self.state(), 'push'))
        self.assertTrue(publish_decision(self.state(), self.state(), 'workflow_dispatch'))

    def test_old_live_state_without_predictions_publishes(self):
        old = self.state(); del old['predictions']
        self.assertTrue(publish_decision(old, self.state(), 'schedule'))

class AppendOnly(unittest.TestCase):
    def setUp(self):
        self.old = ledger_with(['2021-06-14'])
        self.new = copy.deepcopy(self.old)
        rows = synthetic()
        pe.append_for_next(self.new, [r for r in rows if r['day'] < '2021-06-18'],
                           dt.datetime(2021, 6, 18, 6, tzinfo=UTC), 'y' * 64)

    def test_pure_append_passes(self):
        self.assertEqual(pe.check_append_only(self.old, self.new), len(pe.METHOD_ORDER))
        self.assertEqual(pe.check_append_only(self.old, copy.deepcopy(self.old)), 0)

    def test_changed_deleted_or_rewritten_records_fail(self):
        lost = copy.deepcopy(self.new); lost['records'] = lost['records'][:3]
        with self.assertRaises(ValueError): pe.check_append_only(self.old, lost)
        # A fully re-chained rewrite passes verify_chain but must still fail the prefix check.
        rewritten = {'version': pe.VERSION, 'records': []}; prev = pe.ZERO
        for rec in self.new['records']:
            r = {k: v for k, v in rec.items() if k != 'id'}; r['prev'] = prev
            if rec is self.new['records'][0]:
                r['numbers'] = sorted(set(range(5, 15)))
            r['id'] = pe.record_id(r); rewritten['records'].append(r); prev = r['id']
        pe.verify_chain(rewritten)
        with self.assertRaises(ValueError): pe.check_append_only(self.old, rewritten)

    def test_committed_ledger_keeps_21_december_columns(self):
        led = json.loads((ROOT / 'data' / 'predictions.json').read_text(encoding='utf-8'))
        pe.verify_chain(led)
        first = [r for r in led['records'] if r['target_day'] == '2026-12-21']
        self.assertEqual(len(first), 10)  # all ten methods were appended on 2026-12-21
        self.assertEqual(first[0]['id'], '72b2a52bc235143203d36c5295a1a4f96b265d126bae7bd0f02777f3345446a0')
        self.assertEqual(first[0]['numbers'], [16, 18, 20, 21, 27, 28, 31, 37, 38, 40])

    def test_cli_against_base_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp) / 'old.json'; cur = pathlib.Path(tmp) / 'new.json'
            base.write_text(json.dumps(self.old)); cur.write_text(json.dumps(self.new))
            ok = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'check_ledger.py'), '--ledger', str(cur), '--base-file', str(base)],
                                capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            bad = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'check_ledger.py'), '--ledger', str(base), '--base-file', str(cur)],
                                 capture_output=True, text=True)
            self.assertEqual(bad.returncode, 1); self.assertIn('FAILED', bad.stdout)

class DownloadRetry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('audit_archive', ROOT / 'scripts' / 'audit_archive.py')
        cls.mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.mod)

    def opener(self, outcomes):
        calls = []
        class Resp:
            def __init__(self, data): self.data = data
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, n): return self.data[:n]
        def op(req, timeout):
            calls.append(req.full_url); o = outcomes[len(calls) - 1]
            if isinstance(o, Exception): raise o
            return Resp(o)
        return op, calls

    def test_recovers_after_transient_errors(self):
        op, calls = self.opener([OSError('reset'), OSError('timeout'), b'tarih,sayilar\n'])
        raw, attempts = self.mod.fetch('https://example.invalid/x.csv', opener=op, sleep=lambda s: None)
        self.assertEqual((raw, attempts, len(calls)), (b'tarih,sayilar\n', 3, 3))

    def test_gives_up_after_three_attempts(self):
        op, calls = self.opener([OSError('a'), OSError('b'), OSError('c')])
        with self.assertRaises(OSError): self.mod.fetch('https://example.invalid/x.csv', opener=op, sleep=lambda s: None)
        self.assertEqual(len(calls), 3)

    def test_empty_download_is_retried(self):
        op, calls = self.opener([b'', b'ok\n'])
        self.assertEqual(self.mod.fetch('https://example.invalid/x.csv', opener=op, sleep=lambda s: None)[1], 2)

class Workflows(unittest.TestCase):
    def test_schedules_avoid_top_and_half_hour_and_include_draw_day_pass(self):
        import re
        text = (ROOT / '.github' / 'workflows' / 'firebase-deploy.yml').read_text(encoding='utf-8')
        crons = re.findall(r"cron: '([^']+)'", text)
        self.assertIn('17 9 * * 1,5', crons)
        self.assertTrue(all(c.split()[0] not in ('0', '30') for c in crons), crons)
        self.assertIn('check_ledger.py --base origin/main', text)
        self.assertIn('check_ledger.py', (ROOT / '.github' / 'workflows' / 'test.yml').read_text(encoding='utf-8'))

if __name__ == '__main__':
    unittest.main()
