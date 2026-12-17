import unittest,tempfile,pathlib,json,sqlite3,math
from engine import *
from pool_research import *
from exporter import sheet_data
class PoolTests(unittest.TestCase):
 def test_pool_exact(self):
    self.assertEqual(USER_COUPON_POOL,tuple(range(5,42)));self.assertEqual(GLOBAL_RESEARCH_POOL,tuple(range(1,81)))
 def test_edges(self):
    self.assertTrue(valid_set([5,6,7,8,9,10,11,12,13,41]))
    for x in (1,2,3,4,42,80):self.assertFalse(valid_set(sorted([x,6,7,8,9,10,11,12,13,41])))
    self.assertFalse(valid_set([5]*10))
 def test_10000_batches(self):
    for seed in range(10000):self.assertTrue(valid_batch(sample_sets(seed)))
 def test_theory(self):
    self.assertAlmostEqual(sum(pool_probability(k) for k in range(23)),1)
    self.assertAlmostEqual(sum(k*pool_probability(k) for k in range(23)),22*37/80)
    self.assertAlmostEqual(sum(pool_probability(k)*conditional_probability(k,10) for k in range(23)),probability(10))
    self.assertEqual(math.comb(37,10),348330136)
 def test_simulation(self):
    a=simulate_pool(100000,7);self.assertEqual(sum(r['count'] for r in a),100000);self.assertEqual(a,simulate_pool(100000,7))
    self.assertLess(abs(sum(r['observed'] for r in a if r['k']>=10)-sum(pool_probability(k) for k in range(10,23))),.01)
 def test_full_archive_retained(self):
    with tempfile.TemporaryDirectory() as t:
        c=connect(pathlib.Path(t)/'x.db');seed(c);self.assertEqual(len(draws(c)),13);self.assertTrue(any(n>41 for r in descriptive(c) for n in r['numbers']));s=summary(descriptive(c));self.assertEqual(s['observations'],12);self.assertEqual(len(alternative_pools(descriptive(c))),44);self.assertEqual(len(profiles(descriptive(c))),37);self.assertEqual(len(sheet_data(c)),36);c.close()
 def test_database_rejects_invalid(self):
    with tempfile.TemporaryDirectory() as t:
        c=connect(pathlib.Path(t)/'x.db')
        bad=json.dumps({'pool_version':VERSION,'sets':[list(range(1,11))]*10})
        with self.assertRaises(sqlite3.IntegrityError):c.execute("INSERT INTO experiments VALUES(?,?,?,?,?)",('x','2027-01-01','now',bad,'x'))
        c.close()
 def test_diversity(self):
    s=sample_batch(1);d=diversity(s);self.assertEqual(sum(d['counts'].values()),100);self.assertLessEqual(d['coverage'],37)
 def test_empty(self):
    s=summary([]);self.assertIsNone(s['mean']);self.assertIsNone(s['observed_at_least_10'])
 def test_duplicate_year_number(self):
    with tempfile.TemporaryDirectory() as t:
        c=connect(pathlib.Path(t)/'x.db')
        ingest(c,'2025-12-01',102,list(range(1,23)),'a','official_direct')
        ingest(c,'2025-12-05',102,list(range(1,23)),'b','official_direct')
        self.assertEqual(len(eligible(c)),0);self.assertTrue(all(r['status']=='CONFLICTED' for r in draws(c)));c.close()
 def test_walk_forward_batch_counts(self):
    rows=[dict(day=(dt.date(2025,1,1)+dt.timedelta(days=i)).isoformat(),numbers=list(range(1,23)),status='OFFICIAL_VERIFIED') for i in range(25)]
    a=backtest(rows);self.assertEqual(a,backtest(list(reversed(rows))))
    for r in a:self.assertEqual(r['n'],5);self.assertEqual(r['columns'],50);self.assertEqual(sum(r['histogram']),50)
    self.assertEqual(backtest([dict(r,status='SINGLE_SOURCE') for r in rows])[0]['n'],0)
if __name__=='__main__':unittest.main()
