"""Export public seed data only; never publish private local DB or logs."""
import sys, json, tempfile, pathlib, datetime, argparse, hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from engine import ROOT, connect, seed, draws, eligible, descriptive, frequencies, probability, backtest, research_state, import_csv, LOT
from exporter import export
from archive_recovery import load_historical
from research_integrity import coverage,analysis,model_gate,VERSION as RELEASE_VERSION,canonical_hash
parser=argparse.ArgumentParser(); parser.add_argument('--archive-csv',type=pathlib.Path); args=parser.parse_args()
out=ROOT/'public'; out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    c=connect(pathlib.Path(tmp)/'public.sqlite3')
    seed(c)
    archive={'mode':'seed_only','source':None,'sha256':None}
    if args.archive_csv:
        raw=args.archive_csv.read_bytes()
        if len(raw)>20_000_000:raise ValueError('Archive exceeds size limit')
        result=import_csv(c,raw.decode('utf-8-sig'),source=LOT)
        if result['valid']<1:raise ValueError('Archive contained no structurally valid rows')
        archive={'mode':'expanded_single_source','source':LOT,'sha256':hashlib.sha256(raw).hexdigest(),'import':result,'historical':load_historical(c)}
    ds=draws(c)
    state={'draws':ds,'verified':len(eligible(c)),'freq':frequencies(descriptive(c)),'prob':[probability(k) for k in range(11)],'backtest':backtest(eligible(c)),'pool':research_state(descriptive(c)),'logs':[], 'snapshot':max(r['day'] for r in ds),'archive':archive,'release_version':RELEASE_VERSION,'coverage':coverage(ds),'research':analysis(descriptive(c)),'model_gate':model_gate(ds),'dataset_sha256':canonical_hash(ds)}
    (out/'state.json').write_text(json.dumps(state,ensure_ascii=False),encoding='utf8')
    export(c,out/'On_Numara_Master_Database.xlsx')
    c.close()
html=(ROOT/'index.html').read_text(encoding='utf8')
html=html.replace('Yerel araştırma • Türkiye','Firebase Hosting • Salt okunur arşiv')
html=html.replace('Arşiv henüz tam değil.</p>','Arşiv henüz tam değil. Bu web sürümü yalnızca yayınlanan arşiv kopyasını gösterir; tek kaynaklı kayıtlar resmi teyit değildir. Python motoru, güncelleme, yedekleme ve otomasyon yerel uygulamada çalışır.</p>')
start=html.index('<p><button onclick="action(\'/api/sync\'')
end=html.index('</section>',start)
html=html[:start]+'<p><a class="btn" href="/On_Numara_Master_Database.xlsx" download>Excel indir</a></p><p id="msg" role="status"></p>'+html[end:]
start=html.index('<input type="number" id="trials"')
end=html.index('<div class="scroll">',start)
html=html[:start]+'<p class="muted">Teorik olasılıklar. Simülasyon motoru yerel sürümde kullanılabilir.</p>'+html[end:]
start=html.index('<section><h2>10 deneysel sayı kümesi')
end=html.index('<section><h2>Sistem günlükleri',start)
html=html[:start]+html[end:]
html=html.replace('<h2>Sistem günlükleri</h2>','<h2>Yayın durumu ve kaynaklar</h2>')
html=html.replace("const $=id=>document.getElementById(id), token='__TOKEN__';",'const $=id=>document.getElementById(id);')
html=html.replace("fetch('/api/state')","fetch('/state.json')")
html=html.replace("$('logs').textContent=state.logs.map(x=>x.event+' '+x.detail).join('\\n')","$('logs').textContent='Arşivdeki en yeni tarih: '+state.snapshot+' | Arşiv türü: '+state.archive.mode+'\\nOtomatik veri güncellemesi canlı web sürümünde aktif değildir.'")
start=html.index('async function action(')
html=html[:start]+"refresh().catch(e=>{$('msg').textContent='Arşiv yüklenemedi: '+e.message});\n</script></html>"
(out/'index.html').write_text(html,encoding='utf8')
print(f'Hosting snapshot: {len(ds)} draws, {state["verified"]} verified; public/ ready')
