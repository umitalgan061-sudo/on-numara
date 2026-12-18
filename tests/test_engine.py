import unittest,tempfile,pathlib,math,sqlite3,datetime
from engine import *
class Tests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.c=connect(pathlib.Path(self.tmp.name)/'x.db')
 def tearDown(self):self.c.close();self.tmp.cleanup()
 def test_seed(self):seed(self.c);self.assertEqual(len(draws(self.c)),13);self.assertEqual(len(eligible(self.c)),0);self.assertEqual(sum(r['status']=='CONFLICTED' for r in draws(self.c)),1)
 def test_duplicate(self):seed(self.c);seed(self.c);self.assertEqual(self.c.execute('select count(*) from observations').fetchone()[0],26)
 def test_validation(self):self.assertTrue(validate(list(range(1,23))));self.assertFalse(validate([1]*22));self.assertFalse(validate(list(range(60,82))))
 def test_conflict(self):ingest(self.c,'2020-01-01',1,list(range(1,23)),'a','independent:a');ingest(self.c,'2020-01-01',1,list(range(2,24)),'b','independent:b');self.assertEqual(draws(self.c)[0]['status'],'CONFLICTED')
 def test_official_label_not_evidence(self):
    ingest(self.c,'2020-01-01',1,list(range(1,23)),'a','official_direct');self.assertEqual(len(eligible(self.c)),0);self.assertEqual(draws(self.c)[0]['status'],'SINGLE_SOURCE')
 def test_independent_labels_not_evidence(self):
    ingest(self.c,'2020-01-01',1,list(range(1,23)),'a','independent:a');ingest(self.c,'2020-01-01',1,list(range(1,23)),'b','independent:b');self.assertEqual(len(eligible(self.c)),0);self.assertEqual(draws(self.c)[0]['status'],'PENDING_VERIFICATION')
 def test_probability(self):self.assertAlmostEqual(sum(probability(k) for k in range(11)),1);self.assertAlmostEqual(sum(k*probability(k) for k in range(11)),2.75)
 def test_sim(self):a=simulate(10000,1);self.assertEqual(sum(r['count'] for r in a),10000);self.assertEqual(a,simulate(10000,1));self.assertLess(abs(a[3]['observed']-a[3]['theory']),.025)
 def test_sets(self):a=sample_sets(42);self.assertEqual(len(set(map(tuple,a))),10);self.assertTrue(all(validate(x,10) for x in a))
 def test_immutable(self):d=(dt.date.today()+dt.timedelta(days=3)).isoformat();a=experiment(self.c,d,1);self.assertEqual(a,experiment(self.c,d,2));self.assertRaises(sqlite3.IntegrityError,self.c.execute,'delete from experiments')
 def test_import(self):self.assertEqual(import_csv(self.c,'tarih,cekilis,sayilar\n2020-01-01,1,'+' '.join(map(str,range(1,23))))['valid'],1);self.assertEqual(draws(self.c)[0]['status'],'SINGLE_SOURCE')
 def test_backup(self):seed(self.c);p=pathlib.Path(self.tmp.name)/'backup.db';backup(self.c,p);with_c=connect(p);self.assertEqual(len(draws(with_c)),13);with_c.close()
 def test_backtest_gate(self):seed(self.c);self.assertEqual(backtest(eligible(self.c))[0]['n'],0)
if __name__=='__main__':unittest.main()
