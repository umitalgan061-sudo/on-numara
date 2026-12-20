# On Numara — Araştırma Laboratuvarı v0.6.0

Yerel Python uygulaması. Bahis işlemi yok, kazanma avantajı iddiası yok. Çevrimdışı yerel başlangıçta 13 seed ve 21 tarihsel çekiliş (34 farklı tarih); geniş arşiv için CSV eşitlemesi gerekir. 0 bağımsız doğrulanmış kayıt (son yayın denetimi). Veri arşivi eksik. Derin öğrenme, kaynak keşfi, sürekli otomasyon henüz yok.

Windows: BASLAT.bat. Alternatif: Python 3.10+, pip install -r requirements.txt; python app.py. Yerel adres http://127.0.0.1:8788/. Veri data/on_numara.sqlite3 içinde. Excel ekrandan indirilir. Tek seferlik senkronizasyon: python app.py --sync. Test: python -m unittest discover -s tests -v.

Kaynaklar: Lotobak (CC BY 4.0) https://www.lotobak.com.tr/veri/ ; Lotobil https://www.lotobil.com/On-Numara-Butun-Sonuc-Listesi ; resmi kurallar https://www.millipiyangoonline.com/on-numara/kurallar . Kaynak eşleşmesi bağımsız doğrulama değildir. Yalnızca resmi/bağımsız doğrulanan kayıtlar eğitimde kullanılır. 

## Firebase Hosting
Onaylanan proje: `projelerim-8fecd`. Tek yayın hedefi: `on-numara` (https://on-numara.web.app/). Diğer Hosting sitelerine dokunulmaz. `.firebaserc` ve `firebase.json` hedef eşlemesini içerir.

Windows (depo klasöründe, Firebase CLI yetkili hesabıyla):
```powershell
git pull --ff-only
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/audit_archive.py
python scripts/build_hosting.py --archive-csv archive-audit/source.csv
python scripts/verify_workbook.py
# CI dağıtımı canlı arşiv gerileme kontrolü uygular; manuel yayından önce karşılaştırın.
firebase deploy --only hosting:on-numara --project projelerim-8fecd
```
Hosting, salt okunur arşiv ve Excel sunar; Python motoru veya otomasyon çalıştırmaz. Ücretli servis gerekmez.

GitHub Actions otomatik yayın için, mevcut projeye ait yetkili Firebase servis hesabı JSON'unu yalnızca GitHub repository secret olarak `FIREBASE_SERVICE_ACCOUNT` veya `FIREBASE_SERVICE_ACCOUNT_PROJELERIM_8FECD` adıyla tanımlayın. Anahtar commit edilmez veya sohbette paylaşılmaz. Dağıtım yalnızca main dalından, sabit site hedefiyle yapılır; yetki eksikse güvenli şekilde durur. Başka siteleri hedefleyen Firebase CLI tarafından üretilen workflow'ları depoya eklemeyin. `Deploy On Numara to Firebase Hosting` iş akışı manuel de çalıştırılabilir.

## 5–41 araştırma havuzu
Araştırma ve tarihsel çekilişler 1–80 olarak korunur. Yerel deney motoru 10 farklı, sıralı, benzersiz 10 sayı içeren kümeyi yalnızca 5–41 aralığında üretir. Önceki sürümün deneyleri silinmez; yeni çıktılardan ayrılır. Havuz olasılığı ve sabit kolon olasılığı farklıdır. 44 ardışık alternatif havuz sadece betimleyici karşılaştırmadır. 10 milyon denemelik havuz marjinal dağılım simülasyonu Python fonksiyonu olarak mevcut; canlı Hosting yalnızca salt okunur araştırma görüntüsü sunar. 43 Excel sayfası. Model eğitiminde veri yetersiz; doğrulanmış tahmin üstünlüğü yok. Tüm tarihsel arşiv, gelişmiş ML ve otomasyonlar henüz tamamlanmadı.

## Tarihsel arşiv denetimi
Historical archive audit iş akışı her gün 04:15 Türkiye saati için zamanlanmıştır (GitHub gecikmeleri olabilir). Lotobak açık CSV'sini geçici SQLite içine alır, kaynak hash'i ve doğrulama raporuyla Excel/JSON artefaktı üretir. Kaynağın resmî URL içermesi tek başına resmî doğrulama değildir. Çıktı otomatik olarak canlıya veya eğitim verisine aktarılmaz. Aynı yıl/çekiliş numarası birden fazla tarihteyse karantina. 10 kümelik kronolojik backtest yalnızca doğrulanmış veriyle çalışır.

### Geniş arşiv ile yayın
2020 sonrası açık veri kopyasını dahil etmek için `python scripts/audit_archive.py` ardından `python scripts/build_hosting.py --archive-csv archive-audit/source.csv` çalıştırın. Ardından hedefli Firebase deploy komutu aynıdır. Varsayılan çevrimdışı derleme yalnızca 13 başlangıç kaydını içerir; otomatik Firebase yayını geniş arşiv denetimini ve derlemeyi zorunlu tutar, kaynak alınamazsa yeni yayın yapmaz. Arşiv kaynağı ve SHA-256 state.json'da kayıtlıdır; tek kaynaklı gözlemler doğrulanmış veri sayılmaz.

Research integrity: 43 Excel sheets, nominal annual coverage (historical denominator unknown), observation hashes, idempotent SQLite research memory, model training gate, descriptive bootstrap/entropy/lag correlation. Daily 04:45 Istanbul Hosting workflow compares prior live archive and skips unchanged scheduled releases. Failed or shrinking archives are blocked. Source checksums are not official verification.

Historical recovery: 21 August–December 2002 draws from Lotobak's MPİ-derived monthly page, not independently verified. Expanded build combines modern CSV with committed historical facts; hashes remain separate. `python archive_recovery.py --year 2002` collects review-only monthly checkpoints, honors robots.txt, and does not automatically publish staged results. Supported documented years 2002–2012. Browser archive search and status filters. Model readiness exposes chronological split counts and blockers.

## Unified dataset v0.5
Yerel başlangıçta tarihsel kayıtlar yüklenir. `python app.py --archive-csv archive-audit/source.csv --sync` ortak CSV içe aktarımını kullanır; aynı girdilerle Hosting ve yerel snapshot veri hash'i eşleşir. Yerel özel kayıtlar ve geçmiş deneyler korunur, bu nedenle kullanıcı veri tabanı canlı arşivden farklı olabilir. Veri sürümleri ve araştırma özeti yerel SQLite'ta saklanır. Sadece origin etiketleri doğrulama sayılmaz; kanıtlı onay altyapısı tamamlanana kadar kayıtlar doğrulanmamış kalır. Lotobil politika hataları JSON raporuna yazılır ve denetim başarısız olarak görünür; otomatik erişim zorlanmaz. 2003–2020 arşiv genişletme, resmi doğrulama, model eğitimi ve PWA henüz tamamlanmadı.

## Web arayüzü v0.6
Tek `index.html` hem yerel uygulamada (`data-mode="local"`) hem Firebase Hosting'de (`data-mode="static"`) çalışır. `scripts/build_hosting.py` yalnızca üç işaretçiyi işler: modu `static` yapar, `<!--local:start-->…<!--local:end-->` arasındaki yerel araçları çıkarır ve yerel anahtar etiketini siler; işaretçiler bozuksa derleme durur.

Bölümler: son çekiliş ve özet, dönemsel analiz (80 sayılık sıklık haritası, sıralanabilir tablo, doğrulanmış kayıt yoksa ön kayıtlara tek tıkla geçiş), sonuç kontrolü (10 sayıyı bir çekilişle karşılaştırma ve arşivdeki eşleşme dağılımı), arşiv (yıl/durum/sayı filtresi, sayfalama, telefonda kart görünümü, Lotobak biçiminde CSV indirme), frekans grafiği, 5–41 havuzu, olasılık tablosu, okunur veri kalitesi ve model kapısı özetleri, yayın bilgisi. Açık/koyu tema, klavye ve ekran okuyucu desteği, çevrimdışı kullanım (`web/sw.js`, ağ öncelikli; çevrimdışıyken son kopya) ve ana ekrana eklenebilir uygulama bildirimi (`web/manifest.webmanifest`) vardır. CI, 360 px telefon ve 1280 px masaüstü görünümünü Chromium'da sınar ve ekran görüntülerini `browser-screenshots` artefaktı olarak saklar.

Durum etiketleri Türkçe gösterilir: Tek kaynak, Doğrulama bekliyor, Çelişkili, Doğrulanmış. Arayüz tahmin, kupon önerisi veya bahis işlevi içermez.
