import copy, datetime as dt, json, pathlib, random, shutil, subprocess, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import prediction_engine as pe

ROOT = pathlib.Path(__file__).resolve().parents[1]
UTC = dt.timezone.utc

def synthetic(n=260, seed=7, start=dt.date(2021, 1, 4)):
    rnd = random.Random(seed); rows = []; d = start
    while len(rows) < n:
        if d.weekday() in (0, 4):
            rows.append(dict(day=d.isoformat(), numbers=sorted(rnd.sample(range(1, 81), 22)), status='SINGLE_SOURCE'))
        d += dt.timedelta(days=1)
    return rows

class Methods(unittest.TestCase):
    def setUp(self):
        self.rows = synthetic()

    def test_columns_valid_and_inside_range(self):
        cols, train = pe.predict(self.rows, '2099-01-02', 5, 41)
        self.assertEqual(set(cols), set(pe.METHOD_ORDER))
        for c in cols.values():
            self.assertEqual(len(c), 10); self.assertEqual(len(set(c)), 10)
            self.assertTrue(all(5 <= x <= 41 for x in c)); self.assertEqual(c, sorted(c))
        cols2, _ = pe.predict(self.rows, '2099-01-02', 20, 60)
        self.assertTrue(all(20 <= x <= 60 for c in cols2.values() for x in c))

    def test_deterministic(self):
        self.assertEqual(pe.predict(self.rows, '2099-01-02')[0], pe.predict(copy.deepcopy(self.rows), '2099-01-02')[0])

    def test_no_leakage_from_target_or_later(self):
        target = self.rows[200]['day']
        before, _ = pe.predict(self.rows[:200], target)
        tampered = copy.deepcopy(self.rows)
        for r in tampered[200:]:
            r['numbers'] = list(range(1, 23))
        after, train = pe.predict(tampered, target)
        self.assertEqual(before, after); self.assertTrue(all(r['day'] < target for r in train))

    def test_dengeli_spreads_over_bands(self):
        col = pe.predict(self.rows, '2099-01-02')[0]['dengeli']; pool = list(range(5, 42)); size = len(pool)
        for b in range(5):
            band = pool[b * size // 5:(b + 1) * size // 5]
            self.assertEqual(sum(x in band for x in col), 2)

    def test_ortak_comes_from_the_four_methods(self):
        cols = pe.predict(self.rows, '2099-01-02')[0]
        union = set().union(*(cols[m] for m in ('sicak', 'egilim', 'gecikme', 'dengeli')))
        if len(union) >= 10:
            self.assertTrue(set(cols['ortak']) <= union)
        votes = {x: sum(x in cols[m] for m in ('sicak', 'egilim', 'gecikme', 'dengeli')) for x in range(5, 42)}
        self.assertGreaterEqual(min(votes[x] for x in cols['ortak']), max(votes[x] for x in range(5, 42) if x not in cols['ortak']))

    def test_range_validation(self):
        for lo, hi in ((0, 41), (5, 81), (41, 5), (5, 13)):
            with self.assertRaises(ValueError):
                pe.predict(self.rows, '2099-01-02', lo, hi)

    def test_theory(self):
        self.assertAlmostEqual(sum(pe.THEORY), 1.0, places=12)
        self.assertAlmostEqual(pe.EXPECTED_HITS, 2.75)
        self.assertAlmostEqual(sum(k * p for k, p in enumerate(pe.THEORY)), 2.75, places=12)

    def test_retrospective_shape(self):
        r = pe.retrospective(self.rows, last=60)
        self.assertEqual(r['targets'], 60)
        for s in r['summary']:
            self.assertEqual(s['n'], 60); self.assertEqual(sum(s['distribution']), 60)
            self.assertIsNotNone(s['holm_p'])

class Ledger(unittest.TestCase):
    def setUp(self):
        self.rows = synthetic()
        self.last = dt.date.fromisoformat(self.rows[-1]['day'])

    def at(self, day, hour):
        return dt.datetime(day.year, day.month, day.day, hour, tzinfo=pe.TZ)

    def test_next_target_respects_cutoff(self):
        nxt = self.last + dt.timedelta(days=1)
        while nxt.weekday() not in (0, 4):
            nxt += dt.timedelta(days=1)
        self.assertEqual(pe.next_target(self.rows, self.at(nxt, 10)), nxt.isoformat())
        after = pe.next_target(self.rows, self.at(nxt, 19))
        self.assertGreater(after, nxt.isoformat())

    def test_append_is_idempotent_and_chained(self):
        led = {'version': pe.VERSION, 'records': []}; now = self.at(self.last + dt.timedelta(days=1), 9)
        added = pe.append_for_next(led, self.rows, now, 'x' * 64)
        self.assertEqual(len(added), len(pe.METHOD_ORDER))
        self.assertEqual(pe.append_for_next(led, self.rows, now, 'x' * 64), [])
        self.assertTrue(pe.verify_chain(led))
        self.assertTrue(all(r['train_last_day'] < r['target_day'] for r in led['records']))

    def test_tamper_detected(self):
        led = {'version': pe.VERSION, 'records': []}
        pe.append_for_next(led, self.rows, self.at(self.last + dt.timedelta(days=1), 9), 'x' * 64)
        bad = copy.deepcopy(led); bad['records'][2]['numbers'][0] = 99
        with self.assertRaises(ValueError):
            pe.verify_chain(bad)
        gone = copy.deepcopy(led); del gone['records'][1]
        with self.assertRaises(ValueError):
            pe.verify_chain(gone)

    def test_late_record_rejected(self):
        led = {'version': pe.VERSION, 'records': []}
        pe.append_for_next(led, self.rows, self.at(self.last + dt.timedelta(days=1), 9), 'x' * 64)
        rec = led['records'][0]; rec['created_at'] = rec['target_day'] + 'T21:00:00+03:00'; rec['id'] = pe.record_id(rec)
        led['records'] = [rec]
        with self.assertRaises(ValueError):
            pe.verify_chain(led)

    def test_scoring_after_result(self):
        led = {'version': pe.VERSION, 'records': []}
        added = pe.append_for_next(led, self.rows, self.at(self.last + dt.timedelta(days=1), 9), 'x' * 64)
        target = added[0]['target_day']
        recs, live = pe.evaluate_ledger(led, self.rows)
        self.assertTrue(all(r['status'] == 'PENDING' for r in recs))
        draw = dict(day=target, numbers=sorted(added[0]['numbers'] + [x for x in range(42, 81)][:12]), status='SINGLE_SOURCE')
        recs, live = pe.evaluate_ledger(led, self.rows + [draw])
        self.assertEqual(recs[0]['hits'], 10); self.assertTrue(recs[0]['prize_tier'])
        self.assertEqual(sum(s['n'] for s in live), len(pe.METHOD_ORDER))

    def test_update_script_writes_once(self):
        tmp = pathlib.Path(tempfile.mkdtemp()); ledger = tmp / 'p.json'
        cmd = [sys.executable, str(ROOT / 'scripts' / 'update_predictions.py'), '--ledger', str(ledger), '--now', '2099-01-01T06:00:00+00:00']
        out1 = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
        self.assertIn(f'Recorded {len(pe.METHOD_ORDER)} columns', out1)
        out2 = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
        self.assertIn('unchanged', out2)
        pe.verify_chain(json.loads(ledger.read_text()))
        shutil.rmtree(tmp)

    def test_missed_draws_are_listed(self):
        led = {'version': pe.VERSION, 'records': []}
        rows = self.rows[:-3]
        pe.append_for_next(led, rows, self.at(dt.date.fromisoformat(rows[-1]['day']) + dt.timedelta(days=1), 9), 'x' * 64)
        st = pe.state(self.rows, led, now=self.at(self.last + dt.timedelta(days=1), 9))
        recorded = led['records'][0]['target_day']
        self.assertEqual(st['missed'], [r['day'] for r in self.rows[-3:] if r['day'] != recorded])

    def test_update_script_falls_back_to_state_json(self):
        tmp = pathlib.Path(tempfile.mkdtemp()); ledger = tmp / 'p.json'; state = tmp / 'state.json'
        state.write_text(json.dumps({'draws': self.rows}))
        cmd = [sys.executable, str(ROOT / 'scripts' / 'update_predictions.py'), '--ledger', str(ledger), '--state-url', state.as_uri(),
               '--now', (self.at(self.last + dt.timedelta(days=1), 9)).isoformat()]
        out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
        self.assertIn('Recorded', out); self.assertIn('state.json', out)
        recs = json.loads(ledger.read_text())['records']
        self.assertEqual(recs[0]['train_last_day'], self.rows[-1]['day'])
        shutil.rmtree(tmp)

    def test_committed_ledger_is_valid(self):
        if pe.LEDGER.exists():
            self.assertTrue(pe.verify_chain(json.loads(pe.LEDGER.read_text())))

@unittest.skipUnless(shutil.which('node'), 'node not installed')
class JavaScriptParity(unittest.TestCase):
    def test_browser_methods_match_python(self):
        rows = synthetic(330, seed=11)
        targets = [rows[i]['day'] for i in (120, 200, 329)] + ['2099-01-02']
        ranges = [(5, 41), (1, 80), (30, 50)]
        script = ("const p=require(%s);const rows=%s;const out=[];for(const t of %s)for(const [lo,hi] of %s)out.push(p.predict(rows,t,lo,hi));"
                  "console.log(JSON.stringify(out));") % (json.dumps(str(ROOT / 'web' / 'predict.js')), json.dumps(rows), json.dumps(targets), json.dumps(ranges))
        js = json.loads(subprocess.run(['node', '-e', script], capture_output=True, text=True, check=True).stdout)
        py = [pe.predict(rows, t, lo, hi)[0] for t in targets for lo, hi in ranges]
        self.assertEqual(js, py)

if __name__ == '__main__':
    unittest.main()
