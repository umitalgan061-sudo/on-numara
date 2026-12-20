"""Application-side Excel export, generated from SQLite. Requires XlsxWriter."""
from engine import *
from collections import Counter
from pool_research import *
from research_integrity import coverage,evidence,analysis,research_memory,model_gate,VERSION as RELEASE_VERSION

def sheet_data(c):
    ds=draws(c); clean=descriptive(c); verified=eligible(c)
    header=['Tarih','Çekiliş','Durum']+[f'N{i:02}' for i in range(1,23)]+['Kaynaklar','Gözlem sayısı']
    row=lambda r:[r['day'],r['number'],r['status']]+(r['numbers'] or [None]*22)+[' | '.join(r['sources']),r['observations']]
    freq=frequencies(clean); years=Counter(r['day'][:4] for r in clean); months=Counter(r['day'][:7] for r in clean)
    pair=Counter(x for r in clean for x in itertools.combinations(r['numbers'],2)); triple=Counter(x for r in clean for x in itertools.combinations(r['numbers'],3))
    missing=[]
    expected=dt.date(dt.date.today().year,1,1); end=dt.date.today(); present={r['day'] for r in ds}
    while expected<=end:
        if expected.weekday() in (0,4) and expected.isoformat() not in present: missing.append([expected.isoformat(),'Nominal Pazartesi/Cuma takvimine göre beklenen; arşivde yok (iptal veya erteleme doğrulanmadı)'])
        expected+=dt.timedelta(days=1)
    exp=[json.loads(r[0]) for r in c.execute('SELECT body FROM experiments') if valid_experiment_json(r[0])]; results=[]; coupons=[]
    for e in exp:
        target=next((r for r in verified if r['day']==e['target']),None)
        for j,s in enumerate(e['sets'],1):
            coupons.append([e['target'],j,*s,e['method'],e['created']]); results.append([e['target'],j,len(set(s)&set(target['numbers'])) if target else None,'VERIFIED' if target else 'PENDING'])
    sheets = {
      'Ozet': [['Gösterge','Değer'],['Sürüm',RELEASE_VERSION],['Arşivlenen',len(ds)],['Resmi/bağımsız doğrulanan',len(verified)],['Kaynak eşleşmesi bekleyen',sum(r['status']=='PENDING_VERIFICATION' for r in ds)],['Çelişkili',sum(r['status']=='CONFLICTED' for r in ds)],['Analiz kapsamı','Yalnızca çelişkisiz ön kayıtlar; kesin doğrulanmış değil'],['Arşiv tamlığı','Bilinmiyor'],['Teorik sayı olasılığı',22/80]],
      'Tum_Cekilisler':[header]+[row(r) for r in ds], 'Dogrulanmis_Veriler':[header]+[row(r) for r in verified], 'Eksik_Veriler':[['Tarih','Açıklama']]+missing,'Celiskili_Veriler':[header]+[row(r) for r in ds if r['status']=='CONFLICTED'],
      'Sayi_Frekanslari':[['Sayı','Adet','Ön kayıt oranı','Son tarih']]+[[r['number'],r['count'],r['rate'],r['last']] for r in freq], 'Yillik_Analiz':[['Yıl','Çelişkisiz ön kayıt']]+[[k,v] for k,v in sorted(years.items())], 'Aylik_Analiz':[['Ay','Çelişkisiz ön kayıt']]+[[k,v] for k,v in sorted(months.items())],
      'Sayi_Ciftleri':[['Sayı 1','Sayı 2','Adet']]+[[*k,v] for k,v in sorted(pair.items())], 'Sayi_Ucluleri':[['Sayı 1','Sayı 2','Sayı 3','Adet']]+[[*k,v] for k,v in sorted(triple.items())],
      'Ikramiyeler':[['Tarih','Kategori','Kazanan kolon','Kolon başına TL','Kaynak']]+[['2026-11-30',k,n,p,'https://www.lotobak.com.tr/sonuclar/on-numara/2026-11-30/'] for k,n,p in [(10,1,1119458.55),(9,22,27063.8),(8,432,1722.8),(7,4092,345.55),(6,24286,61.25),(0,41986,49.6)]],
      'Oyun_Kurallari':[['Kural','Değer','Kaynak'],['Sayı havuzu',80,RULE],['Çekilen',22,RULE],['Kolon',10,RULE],['İkramiye kategorileri','0,6,7,8,9,10',RULE],['Günler','Pazartesi ve Cuma',RULE]],
      'Model_Performansi':[['Yöntem','Durum'],['Uniform','Teorik referans'],['Frekans','Deneysel; doğrulanmış eğitim verisi yetersiz'],['Derin öğrenme','Uygulanmadı']],
      'Backtesting':[['Yöntem','Test sayısı','Ortalama eşleşme','Brier']]+[[r['method'],r['n'],r['mean_hits'],r['brier']] for r in backtest(verified)],
      'Simulasyonlar':[['Eşleşme','Deneme sayısı','Gözlenen oran','Teorik oran']]+[[r['k'],r['count'],r['observed'],r['theory']] for r in simulate(100000)],
      'Kuponlar':[['Hedef','No']+[f'N{i:02}' for i in range(1,11)]+['Yöntem','Oluşturma']]+coupons,'Kupon_Sonuclari':[['Hedef','No','Eşleşme','Durum']]+results,
      'Veri_Kaynaklari':[['Kaynak','URL','Durum'],['Milli Piyango',RULE,'Kurallar doğrulandı; sonuç sayfası doğrudan okunamadı'],['Lotobak',LOT,'Açık CSV; 2020 sonrası'],['Lotobil',ALT,'Bağımsızlık bilinmiyor; hata saptandı'],['Lotobak arşiv',ARCH,'2002–2012 tarihsel türev kaynak; 2013–Temmuz 2020 aralığı eksik']],
      'Dogrulama_Loglari':[['Tarih','Çekiliş','Sayılar','Kaynak','Köken','Yapısal geçerli','Neden']]+[[r['day'],r['number'],r['nums'],r['source'],r['origin'],r['valid'],r['reason']] for r in c.execute('SELECT * FROM observations ORDER BY day,id')], 'Sistem_Loglari':[['Zaman','Olay','Ayrıntı']]+[list(r) for r in c.execute('SELECT created,event,detail FROM logs ORDER BY id')]}

    s=summary(clean); h=s['history']; p=profiles(clean); w=windows(clean)
    sheets.update({
      'Ozel_37_Sayi_Havuzu':[['Sayı','Aktif']]+[[n,n in POOL] for n in GLOBAL_RESEARCH_POOL],
      'Havuz_Tarihsel_Analiz':[['Tarih','No','Durum','Havuz sayıları','İçeride','Dışarıda','Tek','Çift','Ardışık çift','Koşullu 10 olasılığı']]+[[r['day'],r['number'],r['status'],' '.join(map(str,r['numbers'])),r['count'],r['outside'],r['odd'],r['even'],r['adjacent'],r['conditional_10']] for r in h],
      'Havuz_Frekanslari':[['Sayı','Adet','Oran','Son tarih','Ort. aralık','En uzun gözlenen boşluk']]+[[r['number'],r['count'],r['rate'],r['last'],r['mean_gap'],r['longest_observed_gap']] for r in p],
      'Havuz_Sayi_Ciftleri':[['A','B','Adet']]+[[*k,v] for k,v in sorted(combination_counts(clean,2).items())],
      'Havuz_Sayi_Ucluleri':[['A','B','C','Adet']]+[[*k,v] for k,v in sorted(combination_counts(clean,3).items())],
      'Havuz_Kombinasyonlari':[['Grup boyutu','Teorik kombinasyon adedi']]+[[int(k),v] for k,v in s['combinations'].items()],
      'Havuz_Monte_Carlo':[['Havuz isabeti','Deneme adedi','Gözlenen','Teorik']]+[[r['k'],r['count'],r['observed'],r['theory']] for r in simulate_pool(100000)],
      'Havuz_Backtesting':sheets['Backtesting'],
      'Havuz_Model_Performansi':sheets['Model_Performansi'],
      'Alternatif_Havuz_Analizi':[['Alt sınır','Üst sınır','Ön kayıt','Ortalama isabet']]+[[r['start'],r['end'],r['n'],r['mean']] for r in alternative_pools(clean)],
      'Strateji_Karsilastirma':[['Metrik','Değer'],['Gözlenen kayıt',s['observations']],['Ortalama havuz isabeti',s['mean']],['Teorik ortalama',s['expected']],['Havuzda en az 10 teorik',s['theory_at_least_10']],['Belirli 10 sayının tamamı',s['fixed_column_all_10']],['Kanıt','Tahmin avantajı kanıtlanmadı']],
      'Strateji_Hipotezleri':[['Hipotez','Durum'],['Havuz üstünlüğü','Yetersiz doğrulanmış veri'],['Frekans üstünlüğü','Yetersiz doğrulanmış veri']],
      'Olusturulan_10_Kolon':sheets['Kuponlar'],
      'Kolon_Performans_Gecmisi':sheets['Kupon_Sonuclari'],
      'Havuz_Zaman_Pencereleri':[['Pencere','Kayıt','Yeterli kayıt','Ortalama','En az 10 oranı']]+[[r['window'],r['n'],r['complete'],r['mean'],r['at_least_10']] for r in w],
      'Eski_Deney_Kayitlari':[['Hedef','Tarih','Özet','Durum']]+[[r['target'],r['created'],r['digest'],'Önceki sürüm; yeni kolon ekranından hariç'] for r in c.execute('SELECT * FROM experiments') if not valid_experiment_json(r['body'])]
    })
    cov=coverage(ds); ev=evidence(c); report=analysis(clean); memory=research_memory(c,report); gate=model_gate(ds)
    sheets.update({
      'Yillik_Kapsam':[['Yıl','Bulunan','Doğrulanan','Tek kaynak','Teyit bekliyor','Çelişki','Nominal beklenen','Nominal eksik','Nominal kapsam','Takvim notu']]+[[r[k] for k in ('year','found','verified','single','pending','conflicted','expected_nominal','nominal_missing','nominal_coverage','calendar_basis')] for r in cov],
      'Tek_Kaynakli_Veriler':[header]+[row(r) for r in ds if r['status']=='SINGLE_SOURCE'],
      'Resmi_Dogrulanan':[header]+[row(r) for r in ds if r['status']=='OFFICIAL_VERIFIED'],
      'Bagimsiz_Dogrulanan':[header]+[row(r) for r in ds if r['status']=='CROSS_VERIFIED'],
      'Gozlem_Hashleri':[['Tarih','No','Kaynak','Köken','İçerik özeti SHA256','Alınma zamanı']]+[[r[k] for k in ('day','number','source','origin','observation_sha256','ingested_at')] for r in ev],
      'Arastirma_Hafizasi':[['Kimlik','Veri hash','Yöntem','Durum','N','Ortalama','Sınırlama']]+[[r['id'],r['data_sha256'],r['version'],r['status'],r['n'],r['mean'],r.get('limitations',r['scope'])] for r in memory],
      'Model_Egitim_Kapisi':[['Gösterge','Değer']]+[[k,json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v] for k,v in gate.items()],
    })
    sheets.update(research_sheets(c,ds,clean,verified,cov))
    return sheets

def research_sheets(c,ds,clean,verified,cov):
    import stats_engine, combination_engine, backtest_engine, ml_models, prediction_engine
    from research_integrity import canonical_hash
    st=stats_engine.report(clean,'exploratory_unverified'); data_hash=canonical_hash(ds)
    walk=backtest_engine.run(clean,'exploratory_unverified',data_hash); combos=combination_engine.all_systems(); lab=ml_models.lab_state(ds)
    s=st['structure']; chi=st['chi_square']; ent=st['entropy']; an=st['anomalies']; co=st['co_occurrence']
    pr=prediction_engine.state(clean); ST={'SCORED':'Değerlendirildi','PENDING':'Çekiliş bekleniyor','NO_RESULT':'Sonuç bulunamadı'}
    pred_rows=[['Hedef çekiliş','Yöntem','Kolon (10 sayı)','Durum','İsabet','İkramiye kademesi','Kayıt zamanı','Eğitim son çekiliş','Kayıt kimliği']]+[[r['target_day'],prediction_engine.METHOD_NAMES[r['method']],' '.join(map(str,r['numbers'])),ST.get(r['status'],r['status']),r.get('hits'),('Evet' if r.get('prize_tier') else 'Hayır') if r.get('hits') is not None else None,r['created_at'],r['train_last_day'],r['id']] for r in pr['records']]
    if len(pred_rows)==1:pred_rows.append(['Henüz kayıt yok',None,None,None,None,None,None,None,None])
    retro_rows=[['Yöntem','Hedef','Ort. isabet','Beklenen','Holm p','İkramiye kademesi (gözlenen)','İkramiye kademesi (beklenen)']+[f'{k} isabet' for k in range(11)]]+[[m['name'],m['n'],m['mean_hits'],m['expected'],m['holm_p'],m['prize_hits'],m['prize_expected']]+m['distribution'] for m in pr['retrospective']['summary']]
    try:
        from unified_data import experiments
        exp=experiments(c)
    except Exception:
        exp=[]
    return {
      'Rapor_Bilgisi':[['Alan','Değer'],['Sürüm',RELEASE_VERSION],['Veri seti SHA-256',data_hash],['Oluşturma (UTC)',NOW()],['Kayıt',len(ds)],['Doğrulanmış',len(verified)],['Analiz kapsamı','Keşifsel: çelişkisiz ön kayıtlar; resmî doğrulama değildir'],['Yöntem sürümleri',', '.join([stats_engine.METHOD_VERSION,combination_engine.VERSION,backtest_engine.VERSION,ml_models.VERSION])]],
      'Istatistik_Tek_Cift':[['Tek sayı adedi','Çekiliş','Gözlenen','Teorik']]+[[r['k'],r['count'],r['observed'],r['theory']] for r in s['odd']],
      'Istatistik_Alt_Ust':[['1–40 arası adet','Çekiliş','Gözlenen','Teorik']]+[[r['k'],r['count'],r['observed'],r['theory']] for r in s['low']],
      'Istatistik_Ozet':[['Gösterge','Gözlenen','Teorik / referans'],['Kayıt (n)',s['n'],None],['Tek sayı ortalaması',s['odd_mean'],s['odd_expected']],['1–40 ortalaması',s['low_mean'],s['low_expected']],['Ardışık çift ortalaması',s['consecutive_mean'],s['consecutive_expected']],['Toplam ortalaması',s['sum_mean'],s['sum_expected']],['Toplam std. sapma',s['sum_sd'],s['sum_expected_sd']],['Toplam gecikme-1 korelasyonu',s['sum_lag1'],0],['Ki-kare (79 sd)',chi['statistic'],79],['Ki-kare p',chi['p_value'],None],['Entropi (bit)',ent['bits'],ent['max_bits']],['Holm sonrası anormal sayı',len(an['flagged']),0]],
      'Bayes_Sayi_Analizi':[['Sayı','Adet','Sonsal ortalama','%95 alt','%95 üst','P(oran > %27,5)']]+[[r['number'],r['count'],r['posterior_mean'],r['credible_95'][0],r['credible_95'][1],r['prob_above_reference']] for r in st['bayes']['numbers']],
      'Anomali_Testi':[['Sayı','Adet','z','p','Holm p']]+[[r['number'],r['count'],r['z'],r['p'],r['p_holm']] for r in an['flagged']]+[['Durum',an['status'],'En küçük Holm p',an.get('smallest_p_holm'),'80 test']],
      'Birlikte_Gorulme':[['Tür','Sayılar','Adet','Beklenen']]+[['Çift',' '.join(map(str,r['numbers'])),r['count'],co['pair_expected']] for r in co['pairs']]+[['Üçlü',' '.join(map(str,r['numbers'])),r['count'],co['triple_expected']] for r in co['triples']],
      'Pencere_Frekanslari':[['Pencere','Kayıt','İlk','Son']+[f'S{i:02}' for i in range(1,81)]]+[[w['window'],w['n'],w['first'],w['last']]+w['counts'] for w in st['windows']],
      'Yillik_Yapi':[['Yıl','Kayıt','Tek ortalaması','Toplam ortalaması','Entropi oranı']]+[[r['year'],r['n'],r['odd_mean'],r['sum_mean'],r['entropy_ratio']] for r in st['yearly']],
      'Kolon_Olasiliklari':[['Eşleşme','Olasılık','1 / N']]+[[r['k'],r['probability'],1/r['probability'] if r['probability'] else None] for r in combos['single_column']],
      'Sistem_Kombinasyonlari':[['Sistem','Kolon','Kategori','Beklenen kolon','En az bir kolon olasılığı','Tek kolon olasılığı']]+[[x['n'],x['columns'],r['category'],r['expected_columns'],r['prob_at_least_one'],r['single_column']] for x in combos['systems'] for r in x['categories']],
      'Walk_Forward':[['Pencere','Boyut','Yöntem','Hedef','Ort. Brier','Brier farkı','Holm p (Brier)','Ort. isabet','Beklenen','Holm p (isabet)']]+[[r['config']['window'],r['config']['size'],m['method'],m['targets'],m['mean_brier'],m['brier_diff'],m.get('p_brier_holm'),m['mean_hits'],m['expected_hits'],m.get('p_hits_holm')] for r in walk['runs'] for m in r['methods']]+[['Sonuç',walk['conclusion']]],
      'Yapay_Zeka_Modelleri':[['Model','Aile','Kütüphane','Durum','Eğitim','Doğrulama','Test','Özellikler']]+[[m['name'],m['family'],m['library'] or 'Yok (saf Python)',m['status'],m['train'],m['validation'],m['final_test'],', '.join(m['features'])] for m in lab['models']],
      'Deney_Kayitlari':[['Kimlik','Tür','Yöntem','Veri hash','Parametreler','Sonuç','Tarih']]+[[e['id'],e['kind'],e['method_version'],e['data_sha256'],json.dumps(e['params'],ensure_ascii=False),json.dumps(e['result'],ensure_ascii=False)[:30000],e['created']] for e in exp],
      'Veri_Eksikleri_Yillik':[['Yıl','Bulunan','Nominal beklenen','Nominal eksik','Not']]+[[r['year'],r['found'],r['expected_nominal'],r['nominal_missing'],r['calendar_basis']] for r in cov],
      'Tahmin_Kayitlari':pred_rows,
      'Tahmin_Geriye_Donuk':retro_rows,
      'Bilimsel_Sinirlamalar':[['Konu','Açıklama'],['Tahmin','Adil çekilişte geçmiş sonuçlar gelecekteki sonuçları öngörmez.'],['Doğrulama','Kayıtların büyük çoğunluğu tek kaynaklıdır; resmî/bağımsız doğrulanmış kayıt sayısı: '+str(len(verified))],['Tamlık','2003–Temmuz 2020 arşivi eksik; nominal takvim iptal ve ertelemeleri bilmez.'],['Çoklu test','Çok sayıda karşılaştırma yapıldığından tekil düşük p değerleri rastlantı olabilir; Holm düzeltmesi uygulanır.'],['Model','Doğrulanmış veri 200 kaydın altında olduğu için model eğitilmez.'],['Sistem oyunları','Bir sistemin kolonları birbirine bağımlıdır; maliyet ve ikramiye tutarı varsayılmamıştır.']],
    }

def export(c,path):
    import xlsxwriter
    tmp=str(path)+'.tmp'; w=xlsxwriter.Workbook(tmp,{'strings_to_formulas':False,'strings_to_urls':False}); hdr=w.add_format({'bg_color':'#14243B','font_color':'#FFFFFF','bold':True}); pct=w.add_format({'num_format':'0.0000%'})
    for name,rows in sheet_data(c).items():
        s=w.add_worksheet(name); s.freeze_panes(1,0); s.set_row(0,24)
        for i,r in enumerate(rows): s.write_row(i,0,r,hdr if i==0 else None)
        s.autofilter(0,0,len(rows)-1,len(rows[0])-1); s.set_column(0,0,22); s.set_column(1,len(rows[0])-1,15)
        if name in ('Tum_Cekilisler','Dogrulanmis_Veriler','Celiskili_Veriler'): s.set_column(2,2,27); s.set_column(3,24,6); s.set_column(25,25,65)
        if name=='Sayi_Frekanslari': s.set_column(2,2,18,pct)
        if name=='Simulasyonlar': s.set_column(2,3,20,pct)
        if name in ('Ozet','Veri_Kaynaklari','Oyun_Kurallari','Sistem_Loglari','Rapor_Bilgisi','Bilimsel_Sinirlamalar'): s.set_column(1,2,70)
        if name=='Sayi_Frekanslari' and len(rows)>1:
            chart=w.add_chart({'type':'column'}); chart.add_series({'name':'Görülme adedi','categories':[name,1,0,len(rows)-1,0],'values':[name,1,1,len(rows)-1,1],'fill':{'color':'#E5BB59'}})
            chart.set_title({'name':'1–80 sayı frekansları (ön kayıtlar)'}); chart.set_legend({'none':True}); chart.set_size({'width':900,'height':320}); s.insert_chart('F2',chart)
        if name=='Istatistik_Tek_Cift' and len(rows)>1:
            chart=w.add_chart({'type':'column'}); chart.add_series({'name':'Gözlenen','categories':[name,1,0,len(rows)-1,0],'values':[name,1,2,len(rows)-1,2]}); chart.add_series({'name':'Teorik','categories':[name,1,0,len(rows)-1,0],'values':[name,1,3,len(rows)-1,3]})
            chart.set_title({'name':'Tek sayı adedi: gözlenen ve teorik'}); s.insert_chart('F2',chart)
        if name in NOTES: s.write_comment(0,0,NOTES[name])
    w.close(); os.replace(tmp,path)

NOTES={'Tum_Cekilisler':'Durum sütunu: SINGLE_SOURCE tek kaynak, PENDING_VERIFICATION çoklu kaynak (bağımsız doğrulama değil), CONFLICTED çelişkili.',
       'Walk_Forward':'Her hedef çekilişte yalnızca daha önceki çekilişler kullanıldı. Brier farkı negatifse yöntem tekdüze referanstan iyi, pozitifse kötüdür.',
       'Tahmin_Kayitlari':'Her kolon çekilişten önce, yalnızca önceki çekilişlerle seçildi ve zincirleme SHA-256 ile değiştirilemez biçimde kaydedildi. Adil çekilişte beklenen isabet 2,75’tir.',
       'Tahmin_Geriye_Donuk':'Geriye dönük simülasyon: yöntemler son 200 çekilişe, her seferinde yalnızca önceki veriyle uygulandı. Canlı kayıt değildir.',
       'Sistem_Kombinasyonlari':'Kesin hipergeometrik hesap. Kolonlar bağımsız değildir. Maliyet ve ikramiye tutarı varsayılmadı.',
       'Bayes_Sayi_Analizi':'Önsel Beta dağılımı %27,5 merkezli, 20 gözlem ağırlığında.'}
