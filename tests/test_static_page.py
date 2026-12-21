import importlib.util, pathlib, re, sys, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]

def load_builder():
    source=(ROOT/'scripts'/'build_hosting.py').read_text(encoding='utf8')
    head=source.split('parser=argparse.ArgumentParser()',1)[0]
    namespace={'__file__':str(ROOT/'scripts'/'build_hosting.py')}
    exec(compile(head,'build_hosting_head','exec'),namespace)
    return namespace['build_static_html']

class StaticPageTests(unittest.TestCase):
    def setUp(self):
        self.html=(ROOT/'index.html').read_text(encoding='utf8')
        self.build=load_builder()

    def test_static_build_removes_local_tools_and_token(self):
        out=self.build(self.html)
        self.assertIn('data-mode="static"',out)
        self.assertNotIn('data-mode="local"',out)
        self.assertNotIn('__TOKEN__',out)
        self.assertNotIn('local:start',out)
        for local_id in ('id="yerel"','id="simrun"','id="exprun"','data-action="/api/sync"'):
            self.assertNotIn(local_id,out)
        for required in ('ON NUMARA','id="recentrows"','id="recentwindow"','id="recentscope"','id="latestballs"','id="checkform"','id="archivequery"'):
            self.assertIn(required,out)

    def test_static_build_fails_closed_on_broken_markers(self):
        with self.assertRaises(ValueError):self.build(self.html.replace('data-mode="local"','data-mode="x"'))
        with self.assertRaises(ValueError):self.build(self.html.replace('<!--local:end-->','',1))
        with self.assertRaises(ValueError):self.build(self.html.replace('<meta name="on-numara-token" content="__TOKEN__">',''))

    def test_page_keeps_no_guarantee_and_age_notice(self):
        self.assertIn('kazanma garantisi yoktur',self.html)
        self.assertIn('id="tahmin"',self.html)
        self.assertIn('18 yaşından küçükler',self.html)
        self.assertEqual(len(re.findall(r'<option value="[nd]\d+"|<option value="(?:year|prev|all)"',self.html)),25)

    def test_v10_2_page_elements(self):
        out=self.build(self.html)
        for required in ('id="totop"','id="copystatus"','id="predconsensus"','id="predlast"','id="predsummary"','id="recentauto"','property="og:title"'):
            self.assertIn(required,out)
        self.assertNotIn('Tahmin veya kazanma garantisi sunmaz',self.html)
        self.assertIn('Kazanma garantisi sunmaz',self.html)
        self.assertIn('olasılığını artırmaz',self.html)

    def test_metadata_noscript_and_legacy_download_routes(self):
        import json
        out=self.build(self.html)
        for required in ('<noscript>', 'rel="canonical"', 'property="og:url"', 'name="twitter:card"', 'name="robots"', 'aria-expanded="false"', 'aria-controls="advanced-sections"', 'id="advanced-sections"', 'id="frekans"', 'id="istatistik"'):
            self.assertIn(required,out)
        config=json.loads((ROOT/'firebase.json').read_text(encoding='utf8'))['hosting']
        rewrites={r['source']:r['destination'] for r in config.get('rewrites',[])}
        self.assertEqual(rewrites.get('/api/state'),'/state.json')
        self.assertEqual(rewrites.get('/excel'),'/On_Numara_Master_Database.xlsx')
        headers={h['source']:{x['key']:x['value'] for x in h['headers']} for h in config['headers']}
        self.assertEqual(headers['/api/state']['Content-Type'],'application/json; charset=utf-8')
        self.assertIn('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers['/excel']['Content-Type'])
        self.assertIn('YEDAM',out)

    def test_every_data_table_has_accessible_caption(self):
        out=self.build(self.html)
        self.assertEqual(len(re.findall(r'<table\\b',out)),len(re.findall(r'<caption\\b',out)))
        self.assertGreaterEqual(len(re.findall(r'<caption\\b',out)),20)
        self.assertEqual(len(re.findall(r'<th\\b',out)),len(re.findall(r'<th[^>]*scope=',out)))

    def test_pwa_assets_exist(self):
        import json
        manifest=json.loads((ROOT/'web'/'manifest.webmanifest').read_text(encoding='utf8'))
        self.assertEqual(manifest['start_url'],'./')
        self.assertIn('__BUILD__',(ROOT/'web'/'sw.js').read_text(encoding='utf8'))
        self.assertTrue((ROOT/'web'/'icon.svg').read_text(encoding='utf8').startswith('<svg'))

if __name__=='__main__':unittest.main()
