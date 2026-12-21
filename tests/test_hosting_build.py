import unittest, pathlib, subprocess, sys, tempfile, json, csv
class HostingBuildTests(unittest.TestCase):
 def test_expanded_build_source_metadata(self):
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)/'source.csv'
        with p.open('w',newline='',encoding='utf-8') as out:
            w=csv.writer(out);w.writerow(['tarih','cekilis','sayilar']);w.writerow(['2024-01-01',1,' '.join(map(str,range(1,23)))])
        root=pathlib.Path(__file__).resolve().parents[1]
        subprocess.run([sys.executable,str(root/'scripts/build_hosting.py'),'--archive-csv',str(p)],cwd=root,check=True,capture_output=True)
        data=json.loads((root/'public/state.json').read_text(encoding='utf8'))
        self.assertEqual(data['archive']['mode'],'expanded_single_source')
        self.assertEqual(data['verified'],0);historical=json.loads((root/'data/historical_observations.json').read_text(encoding='utf8'));self.assertEqual(len(data['draws']),14+len(historical))
        self.assertGreaterEqual(len(historical),13)
        for row in historical:
            self.assertTrue(any(r['day']==row['day'] and r['numbers']==row['nums'] and r['status']=='SINGLE_SOURCE' for r in data['draws']))
        self.assertTrue(any(r['day']=='2024-01-01' and r['status']=='SINGLE_SOURCE' for r in data['draws']))
        self.assertEqual(len(data['archive']['sha256']),64)
        self.assertEqual(data['pool']['summary']['size'],37)
        self.assertNotIn('__TOKEN__',(root/'public/index.html').read_text(encoding='utf8'))
        self.assertTrue((root/'public/robots.txt').exists())
        self.assertIn('Sitemap: https://on-numara.web.app/sitemap.xml',(root/'public/robots.txt').read_text(encoding='utf8'))
        sitemap=(root/'public/sitemap.xml').read_text(encoding='utf8')
        self.assertIn('https://on-numara.web.app/',sitemap)
if __name__=='__main__':unittest.main()
