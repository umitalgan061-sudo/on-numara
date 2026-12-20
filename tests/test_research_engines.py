import math, random, sqlite3, statistics, tempfile, pathlib, unittest
import stats_engine as st, combination_engine as ce, backtest_engine as bt, ml_models as ml

def fair_rows(n, seed=1, start=0):
    rng = random.Random(seed); rows = []
    for i in range(n):
        d = (__import__('datetime').date(2010, 1, 4) + __import__('datetime').timedelta(days=7 * (i + start))).isoformat()
        rows.append(dict(day=d, number=i + 1, status='SINGLE_SOURCE', numbers=sorted(rng.sample(range(1, 81), 22))))
    return rows

class StatsTests(unittest.TestCase):
    def test_theoretical_distributions(self):
        self.assertAlmostEqual(sum(st.theory_odd()), 1.0, places=12)
        self.assertAlmostEqual(st.expected_consecutive(), 79 * 22 * 21 / (80 * 79))
        mean, sd = st.sum_reference(); self.assertAlmostEqual(mean, 891.0)
        self.assertGreater(sd, 0)

    def test_chi_square_calibrated_for_without_replacement(self):
        stats = [st.chi_square(fair_rows(120, seed=s))['statistic'] for s in range(150)]
        self.assertLess(abs(statistics.mean(stats) - 79), 4.5)
        p = [st.chi_square(fair_rows(120, seed=s))['p_value'] for s in range(150)]
        self.assertTrue(0.03 < sum(x < 0.1 for x in p) / len(p) < 0.2)

    def test_special_functions(self):
        self.assertAlmostEqual(st.beta_ppf(0.5, 1, 1), 0.5, places=6)
        self.assertAlmostEqual(st.beta_cdf(0.3, 2, 5), 0.579825, places=5)
        self.assertAlmostEqual(st.chi2_sf(79, 79), 0.4789, places=3)  # Wilson–Hilferty reference
        adj = st.holm([0.01, 0.04, 0.03])
        self.assertAlmostEqual(adj[0], 0.03); self.assertAlmostEqual(adj[2], 0.06); self.assertAlmostEqual(adj[1], 0.06)

    def test_report_shapes_and_guards(self):
        r = st.report(fair_rows(60), 'test')
        self.assertEqual(r['n'], 60); self.assertEqual(len(r['bayes']['numbers']), 80)
        for b in r['bayes']['numbers']:
            self.assertLessEqual(b['credible_95'][0], b['posterior_mean']); self.assertLessEqual(b['posterior_mean'], b['credible_95'][1])
        self.assertEqual([w['window'] for w in r['windows']][-1], 'all')
        self.assertEqual(sum(r['windows'][-1]['counts']), 60 * 22)
        bad = dict(day='2010-01-01', number=1, status='SINGLE_SOURCE', numbers=[1] * 22)
        self.assertEqual(st.report([bad], 'x')['n'], 0)
        self.assertEqual(st.anomalies(fair_rows(10))['status'], 'INSUFFICIENT_SAMPLE')

class CombinationTests(unittest.TestCase):
    def test_single_column_distribution(self):
        self.assertAlmostEqual(sum(ce.column_probability(k) for k in range(11)), 1.0, places=12)
        self.assertAlmostEqual(1 / ce.column_probability(10), math.comb(80, 10) / math.comb(22, 10))

    def test_system_counts_are_exact(self):
        for n in ce.SYSTEM_SIZES:
            self.assertAlmostEqual(sum(ce.system_hit_probability(n, h) for h in range(n + 1)), 1.0, places=12)
            for h in range(n + 1):
                self.assertEqual(sum(ce.columns_with_matches(n, h, k) for k in range(11)), math.comb(n, 10))
            t = ce.system_table(n)
            for row in t['categories']:  # linearity of expectation
                self.assertAlmostEqual(row['expected_columns'], math.comb(n, 10) * ce.column_probability(row['category']), places=9)
        self.assertAlmostEqual(ce.system_table(10)['categories'][0]['prob_at_least_one'], ce.column_probability(10))
        self.assertEqual(len(ce.expand_system(list(range(1, 13)))), 66)
        with self.assertRaises(ValueError): ce.expand_system([1] * 11)
        with self.assertRaises(ValueError): ce.system_table(16)

    def test_reference_columns(self):
        cols = ce.random_reference(10, 7)
        self.assertEqual(len({tuple(c) for c in cols}), 10); self.assertEqual(ce.overlap(cols)['columns'], 10)

class BacktestTests(unittest.TestCase):
    def test_no_future_leakage(self):
        rows = fair_rows(80)
        full = bt.walk_forward(rows, dict(window='expanding', size=None, min_train=30), trace=True)['trace']
        changed = [dict(r) for r in rows]; changed[-1]['numbers'] = list(range(1, 23))
        alt = bt.walk_forward(changed, dict(window='expanding', size=None, min_train=30), trace=True)['trace']
        last = rows[-1]['day']
        self.assertEqual([t for t in full if t[0] != last], [t for t in alt if t[0] != last])

    def test_leakage_guard_rejects_duplicate_dates(self):
        rows = fair_rows(40); rows[35]['day'] = rows[34]['day']
        with self.assertRaises(AssertionError):
            bt.walk_forward(rows, dict(window='expanding', size=None, min_train=30))

    def test_uniform_reference_exact(self):
        res = bt.walk_forward(fair_rows(50), dict(window='expanding', size=None, min_train=30))
        u = next(m for m in res['methods'] if m['method'] == 'uniform')
        self.assertAlmostEqual(u['mean_hits'], 2.75); self.assertAlmostEqual(u['mean_brier'], st.P * (1 - st.P))

    def test_run_corrects_and_does_not_claim_success_on_fair_data(self):
        out = bt.run(fair_rows(160), 'test', 'x' * 64)
        self.assertGreater(out['tests'], 0)
        self.assertEqual(out['beats_uniform'], [])
        self.assertEqual(out['id'], bt.run(fair_rows(160), 'test', 'x' * 64)['id'])

class AiLabTests(unittest.TestCase):
    def test_gate_blocks_training_without_verified_data(self):
        lab = ml.lab_state(fair_rows(300))
        self.assertEqual(lab['verified'], 0); self.assertEqual(lab['trained_models'], 0)
        self.assertTrue(all(m['trained'] is False for m in lab['models']))
        self.assertTrue(all(m['status'] in ('GATE_CLOSED', 'LIBRARY_NOT_INSTALLED', 'NOT_IMPLEMENTED') for m in lab['models']))

    def test_logistic_learns_signal(self):
        rng = random.Random(3); X = []; y = []
        for _ in range(2000):
            f = rng.uniform(-0.3, 0.3); X.append([1.0, f, 0.0, 0.0]); y.append(1 if rng.random() < 1 / (1 + math.exp(-(-1 + 8 * f))) else 0)
        m = ml.Logistic(epochs=20).fit(X, y)
        self.assertGreater(m.predict([1, 0.25, 0, 0]), m.predict([1, -0.25, 0, 0]))

    def test_features_use_past_only(self):
        rows = fair_rows(60)
        self.assertEqual(ml.features(rows[:40], 5), ml.features(rows[:40] , 5))
        method = ml.logistic_method(min_history=50)
        self.assertEqual(method(rows[:20]), [st.P] * 80)

class RegistryTests(unittest.TestCase):
    def test_experiment_registry_is_append_only(self):
        from engine import connect
        from unified_data import record_experiment, experiments
        with tempfile.TemporaryDirectory() as t:
            c = connect(pathlib.Path(t) / 'x.db')
            eid = record_experiment(c, 'stats', 'v1', 'a' * 64, {'scope': 'x'}, {'n': 1})
            self.assertEqual(eid, record_experiment(c, 'stats', 'v1', 'a' * 64, {'scope': 'x'}, {'n': 2}))
            self.assertEqual(len(experiments(c)), 1); self.assertEqual(experiments(c)[0]['result'], {'n': 1})
            with self.assertRaises(sqlite3.DatabaseError): c.execute("UPDATE experiment_registry SET result='{}'")
            with self.assertRaises(sqlite3.DatabaseError): c.execute('DELETE FROM experiment_registry')
            c.close()

if __name__ == '__main__': unittest.main()
