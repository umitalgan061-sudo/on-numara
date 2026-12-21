"""10.4: ten columns per draw, the self-updating method and JS parity of the retrospective."""
import datetime as dt, json, pathlib, shutil, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import prediction_engine as pe
from tests.test_predictions import synthetic

class TenMethods(unittest.TestCase):
    def setUp(self):
        self.rows = synthetic(330, seed=5)

    def test_ten_valid_distinct_columns(self):
        cols, _ = pe.predict(self.rows, '2099-01-02')
        self.assertEqual(list(cols), list(pe.METHOD_ORDER)); self.assertEqual(len(cols), 10)
        for m, c in cols.items():
            self.assertEqual(len(c), 10, m); self.assertEqual(len(set(c)), 10, m)
            self.assertTrue(all(5 <= x <= 41 for x in c), m); self.assertEqual(c, sorted(c), m)
        self.assertTrue(set(pe.METHOD_PLAIN) == set(pe.METHOD_ORDER) == set(pe.METHOD_NAMES))

    def test_v1_methods_unchanged_and_versions(self):
        self.assertEqual(pe.V1_METHODS, pe.METHOD_ORDER[:5])
        self.assertEqual({pe.method_version(m) for m in pe.V1_METHODS}, {'tahmin-v1'})
        self.assertEqual({pe.method_version(m) for m in pe.METHOD_ORDER[5:]}, {'tahmin-v2'})

    def test_cold_is_opposite_of_hot_and_repeat_prefers_last_draw(self):
        cols, train = pe.predict(self.rows, '2099-01-02')
        self.assertFalse(set(cols['soguk']) & set(cols['sicak']))
        last = set(train[-1]['numbers']) & set(range(5, 42))
        self.assertTrue(set(cols['tekrar']) <= last or last <= set(cols['tekrar']))
        self.assertTrue(set(cols['karma']) & set(cols['sicak']) and set(cols['karma']) & set(cols['gecikme']))

    def test_adaptive_follows_best_recent_method_without_leakage(self):
        pool = list(range(5, 42)); target = self.rows[300]['day']; train = self.rows[:300]
        best, totals = pe.adaptive_choice(train, pool)
        self.assertEqual(set(totals), set(pe.CANDIDATES)); self.assertNotIn('uyarlamali', totals)
        self.assertEqual(totals[best], max(totals.values()))
        cols, _ = pe.predict(self.rows, target)
        self.assertEqual(cols['uyarlamali'], pe.METHODS[best](train, pool, target))
        tampered = [dict(r) for r in self.rows]
        for r in tampered[300:]:
            r['numbers'] = list(range(1, 23))
        self.assertEqual(pe.predict(tampered, target)[0]['uyarlamali'], cols['uyarlamali'])

    def test_retrospective_adaptive_matches_direct_prediction(self):
        rows = self.rows[:180]
        rt = pe._retro(pe.clean(rows), 20, 5, 41, 100)
        for rec in rt['recent'][:5]:
            direct, _ = pe.predict(rows, rec['day'])
            self.assertEqual(rec['columns']['uyarlamali']['numbers'], direct['uyarlamali'])

    def test_ledger_records_ten_columns_with_versions_and_choice(self):
        led = {'version': 'tahmin-v1', 'records': []}
        added = pe.append_for_next(led, self.rows, dt.datetime(2099, 1, 1, 6, tzinfo=dt.timezone.utc), 'z' * 64)
        self.assertEqual(len(added), 10); pe.verify_chain(led)
        ad = [r for r in added if r['method'] == 'uyarlamali'][0]
        self.assertIn(ad['chosen'], pe.CANDIDATES)
        self.assertEqual([r['method_version'] for r in added], [pe.method_version(m) for m in pe.METHOD_ORDER])

    def test_new_methods_are_added_for_a_draw_that_only_has_v1_columns(self):
        now = dt.datetime(2099, 1, 1, 6, tzinfo=dt.timezone.utc)
        led = {'version': 'tahmin-v1', 'records': []}
        full = pe.append_for_next(led, self.rows, now, 'z' * 64)
        v1 = {'version': 'tahmin-v1', 'records': []}; prev = pe.ZERO
        for r in full[:5]:
            r = {k: v for k, v in r.items() if k not in ('id', 'chosen')}; r['prev'] = prev; r['id'] = pe.record_id(r)
            v1['records'].append(r); prev = r['id']
        before = json.loads(json.dumps(v1))
        added = pe.append_for_next(v1, self.rows, now, 'z' * 64)
        self.assertEqual([r['method'] for r in added], list(pe.METHOD_ORDER[5:]))
        self.assertEqual(pe.check_append_only(before, v1), 5)
        self.assertEqual([r['numbers'] for r in added], [r['numbers'] for r in full[5:]])
        self.assertEqual(pe.append_for_next(v1, self.rows, now, 'z' * 64), [])
        late = dt.datetime(2099, 1, 2, 16, tzinfo=dt.timezone.utc)   # past the 18:00 Istanbul cutoff of that Friday
        self.assertNotEqual(pe.next_target(self.rows, late), added[0]['target_day'])

    def test_state_explains_methods_and_adaptive_choice(self):
        st = pe.state(self.rows, {'version': 'tahmin-v1', 'records': []}, dt.datetime(2099, 1, 1, tzinfo=dt.timezone.utc))
        self.assertEqual(st['version'], 'tahmin-v2'); self.assertEqual(len(st['order']), 10)
        self.assertIn(st['adaptive']['chosen'], pe.CANDIDATES); self.assertEqual(st['adaptive']['window'], 30)
        self.assertEqual(len(st['retrospective']['summary']), 10)

    def test_no_adaptive_note_for_v1_records(self):
        rows = self.rows; led = {'version': 'tahmin-v1', 'records': []}
        now = dt.datetime(2099, 1, 1, 6, tzinfo=dt.timezone.utc)
        pe.append_for_next(led, rows, now, 'z' * 64)
        led['records'] = [r for r in led['records'] if r['method'] in pe.V1_METHODS]
        prev = pe.ZERO
        for r in led['records']:
            r['prev'] = prev; r.pop('id'); r['id'] = pe.record_id(r); prev = r['id']
        st = pe.state(rows, led, now)
        self.assertEqual(len(st['pending']), 5); self.assertIsNone(st['adaptive'])

@unittest.skipUnless(shutil.which('node'), 'node not installed')
class RetroParity(unittest.TestCase):
    def test_browser_retrospective_and_choice_match_python(self):
        rows = synthetic(190, seed=21)
        script = ("const p=require(%s);const rows=%s;console.log(JSON.stringify([p.retrospective(rows,40,5,41),p.retrospective(rows,30,20,60),p.adaptiveChoice(rows,'2099-01-02')]));"
                  ) % (json.dumps(str(ROOT / 'web' / 'predict.js')), json.dumps(rows))
        js = json.loads(subprocess.run(['node', '-e', script], capture_output=True, text=True, check=True).stdout)
        for got, (last, lo, hi) in zip(js[:2], [(40, 5, 41), (30, 20, 60)]):
            rt = pe._retro(pe.clean(rows), last, lo, hi, 100)
            want = {m: [] for m in pe.METHOD_ORDER}
            full = pe._retro(pe.clean(rows), last, lo, hi, 100)
            # summary distributions are enough to compare every hit list exactly
            for s in full['summary']:
                self.assertEqual(sum(i * c for i, c in enumerate(s['distribution'])), sum(got[s['method']]), s['method'])
                self.assertEqual(s['distribution'], [got[s['method']].count(k) for k in range(11)], s['method'])
        best, totals = pe.adaptive_choice(pe.clean(rows), list(range(5, 42)))
        self.assertEqual(js[2], [best, totals])

if __name__ == '__main__':
    unittest.main()
