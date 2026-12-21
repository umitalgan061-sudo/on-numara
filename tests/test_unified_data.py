import pathlib, tempfile, unittest
from engine import connect, draws, experiment, dt, eligible
from unified_data import initialize, snapshot

class UnifiedDataTests(unittest.TestCase):
    def test_same_input_same_dataset(self):
        with tempfile.TemporaryDirectory() as folder:
            p=pathlib.Path(folder)/'modern.csv'
            p.write_text('tarih,cekilis,sayilar\n2024-01-01,1,'+' '.join(map(str,range(1,23))),encoding='utf8')
            a,b=connect(':memory:'),connect(':memory:')
            try:
                archive=initialize(a,p); initialize(b,p)
                sa=snapshot(a,archive,persist=True); sb=snapshot(b,persist=True)
                self.assertEqual(sa['draws'],sb['draws'])
                self.assertEqual(sa['dataset_sha256'],sb['dataset_sha256'])
                self.assertEqual(sa['dataset']['draw_count'],len(draws(a)))
                self.assertEqual(sa['verified'],0)
                self.assertEqual(sa['pool']['summary']['size'],37)
                initialize(a,p); snapshot(a,persist=True)
                self.assertEqual(a.execute('select count(*) from dataset_versions').fetchone()[0],1)
                self.assertEqual(a.execute('select count(*) from research_memory').fetchone()[0],1)
            finally: a.close(); b.close()

    def test_bundled_history_and_private_records_preserved(self):
        c=connect(':memory:')
        try:
            initialize(c)
            old=draws(c)
            self.assertGreaterEqual(len(old),26)
            self.assertEqual(old[0]['day'],'2002-08-12')
            c.execute("INSERT INTO logs(created,event,detail) VALUES('2026-01-01','PRIVATE_TEST','not public')")
            c.commit()
            initialize(c)
            self.assertEqual(draws(c),old)
            self.assertEqual(snapshot(c)['logs'],[])
            self.assertTrue(any(x['event']=='PRIVATE_TEST' for x in snapshot(c,include_logs=True)['logs']))
        finally: c.close()

    def test_bad_csv_header_does_not_mutate(self):
        c=connect(':memory:')
        try:
            with tempfile.TemporaryDirectory() as folder:
                p=pathlib.Path(folder)/'bad.csv'
                p.write_text('wrong,header\n1,2')
                with self.assertRaises(ValueError): initialize(c,p)
                self.assertEqual(draws(c),[])
        finally: c.close()

class TodayIsNotMissing(unittest.TestCase):
    def test_todays_draw_day_is_not_counted_missing(self):
        import datetime as _d
        from unittest import mock
        import unified_data, research_integrity
        monday=_d.date(2026,12,21)
        class Fake(_d.date):
            @classmethod
            def today(cls): return monday
        rows=[{'day':'2026-12-18','numbers':list(range(1,23)),'status':'SINGLE_SOURCE'}]
        with mock.patch.object(unified_data._dt,'date',Fake), mock.patch.object(research_integrity.dt,'date',Fake):
            q=unified_data.quality(rows)
            self.assertNotIn('2026-12-21',q['current_year_nominal_missing'])
            self.assertIn('2026-12-14',q['current_year_nominal_missing'])
            cov={r['year']:r for r in research_integrity.coverage(rows)}[2026]
            self.assertEqual(cov['expected_nominal'],101)
            self.assertEqual(cov['nominal_missing'],100)
