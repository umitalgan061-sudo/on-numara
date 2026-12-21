"""Export public seed data only; never publish private local DB or logs."""
import sys, json, tempfile, pathlib, datetime, argparse, hashlib, re, shutil
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from engine import ROOT, connect, seed, draws, eligible, descriptive, frequencies, probability, backtest, research_state, import_csv, LOT
from exporter import export
from unified_data import initialize, snapshot
from research_integrity import VERSION

CSP_META="default-src 'self'; script-src 'self'; worker-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; manifest-src 'self'; base-uri 'none'; object-src 'none'; form-action 'self'"

def build_static_html(html):
    """Turn the local page into the read-only Hosting page without string surgery on content."""
    if html.count('data-mode="local"')!=1:raise ValueError('index.html mode marker missing')
    html=html.replace('data-mode="local"','data-mode="static"')
    starts,ends=html.count('<!--local:start-->'),html.count('<!--local:end-->')
    if starts<1 or starts!=ends:raise ValueError('Unbalanced local-only markers')
    html,removed=re.subn(r'<!--local:start-->(?:(?!<!--local:start-->).)*?<!--local:end-->','',html,flags=re.S)
    if removed!=starts or 'local:start' in html or 'local:end' in html:raise ValueError('Unbalanced local-only markers')
    html,tokens=re.subn(r'<meta name="on-numara-token"[^>]*>\n?','',html)
    if tokens!=1 or '__TOKEN__' in html:raise ValueError('Local token marker not removed')
    if html.count('<meta charset="utf-8">')!=1:raise ValueError('Charset marker missing')
    html=html.replace('<meta charset="utf-8">','<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="'+CSP_META+'">')
    return html

parser=argparse.ArgumentParser(); parser.add_argument('--archive-csv',type=pathlib.Path); args=parser.parse_args()
out=ROOT/'public'; out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    c=connect(pathlib.Path(tmp)/'public.sqlite3')
    archive=initialize(c,args.archive_csv,include_historical=args.archive_csv is not None)
    state=snapshot(c,archive,persist=True)
    ds=state['draws']
    (out/'state.json').write_text(json.dumps(state,ensure_ascii=False),encoding='utf8')
    export(c,out/'On_Numara_Master_Database.xlsx')
    c.close()
html=build_static_html((ROOT/'index.html').read_text(encoding='utf8'))
(out/'index.html').write_text(html,encoding='utf8')
build_id=(VERSION+'-'+state['dataset_sha256'][:12]).replace('.','-')
for name in ('manifest.webmanifest','icon.svg','predict.js','app.js','mc-worker.js'):
    shutil.copyfile(ROOT/'web'/name,out/name)
(out/'sw.js').write_text((ROOT/'web'/'sw.js').read_text(encoding='utf8').replace('__BUILD__',build_id),encoding='utf8')
(out/'robots.txt').write_text('User-agent: *\\nAllow: /\\nSitemap: https://on-numara.web.app/sitemap.xml\\n',encoding='utf8')
(out/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://on-numara.web.app/</loc></url></urlset>\\n',encoding='utf8')
print(f'Hosting snapshot: {len(ds)} draws, {state["verified"]} verified; public/ ready')
