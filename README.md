# On Numara — Araştırma Laboratuvarı 10.6

On Numara çekilişleri için otomatik güncellenen arşiv, 5–41 aralığında tahmin kolonları ve bunların kayıtlı karnesi, betimleyici istatistik, olasılık, Monte Carlo, kombinasyon ve walk-forward backtesting platformu. Bahis veya kupon işlemi yoktur; kazanma garantisi veya tahmin üstünlüğü iddia edilmez. Adil çekilişlerde geçmiş sonuçlar gelecekteki sonuçları öngörmez.

- Canlı (salt okunur): https://on-numara.web.app/ — Firebase projesi `projelerim-8fecd`, tek hedef `on-numara`.
- Yerel uygulama (tam özellik): Windows'ta `BASLAT.bat`; diğerlerinde Python 3.10+, `pip install -r requirements.txt`, `python app.py` → http://127.0.0.1:8788/

## Gerçek durum (21 Aralık 2026)\n\n10.6 denetim dalı; sayısal giriş doğrulaması, Excel uyumlu CSV ayraçları/atıf bilgisi, eski ve yeni JSON/Excel rotaları, çevrimdışı önbellek bildirimi, açıklayıcı Monte Carlo metinleri ve WCAG 2.2 tarayıcı kapısını güçlendirir.
| Alan | Durum |
|---|---|
| Arşiv | 2002 (21), 2003–Kasım 2012 (517, yeni kurtarıldı), Ağustos 2020 sonrası açık CSV. Aralık 2012–Temmuz 2020 eksik. |
| Doğrulama | 0 resmî/bağımsız doğrulanmış kayıt; kayıtlar tek kaynaklı ön kayıttır. |
| İstatistik | Frekans, dönemsel/özel aralık, Wilson, tek/çift, alt/üst, ardışık, çift/üçlü, ki-kare (yerine koymadan düzeltmeli), entropi, Bayes, Holm düzeltmeli anomali, yıllık yapı. |
| Olasılık | 0–10 eşleşmenin kesin olasılıkları; 10–15 sayılık sistemler (bağımlılık hesaba katılarak). |
| Monte Carlo | Tarayıcıda Web Worker (25 milyona kadar, tohumlu, iptal edilebilir); yerelde Python. |
| Backtesting | Genişleyen ve kayan pencereli walk-forward, sızıntı koruması, Holm. Keşifsel veride hiçbir yöntem tekdüze referansı geçmedi. |
| Yapay zekâ | Model kaydı ve eğitim kapısı; doğrulanmış veri olmadığı için model eğitilmedi. Ağır kütüphaneler bağımlılık değildir. |
| Hafıza | Değiştirilemez deney kaydı (SQLite); Hosting yayın sürümünün kaydını gösterir. |
| Tahmin merkezi | Her çekilişten önce 10 yöntemle (biri son 30 çekilişte en iyi yöntemi izleyen, kendini güncelleyen yöntem) 5–41 aralığından 10 kolon; otomatik düz Türkçe çekiliş raporu; sade görünüm ve "Gelişmiş analizler" düğmesi; `data/predictions.json` içinde zincirleme SHA-256 ile değiştirilemez kayıt; çekiliş sonrası isabet analizi, canlı karne ve son 200 çekilişlik geriye dönük karne. Tarayıcıda istenen aralıkla kolon üretme, cihazda kaydetme ve herhangi bir kolonu geçmişte analiz etme. |
| Canlı veri | GitHub Actions açık CSV'yi (3 denemeyle) her gece, Pazartesi/Cuma öğlen (kolon kaydı güvenlik turu) ve akşam iki kez çeker, tahmin kaydını günceller ve yayınlar. Defterin yalnızca sona eklendiği her PR, push ve yayında denetlenir. |
| Yedek kayıt | Açık CSV'ye ulaşılamazsa kolonlar canlı sitedeki son arşiv kopyasıyla yine çekilişten önce kaydedilir; yayın yapılmaz, iş akışı hata verir. Kaydedilemeyen çekilişler sitede listelenir. |
| Erişilebilirlik | CI'daki Chromium tarayıcı testinde axe-core WCAG 2.2 A/AA etiketleriyle masaüstü, telefon ve ek yeniden akış genişliklerinde çalışır; ciddi ve kritik bulgu yayını durdurur. |
| Excel | 61 sayfa; filtre, sabit başlık, açıklama, grafik, rapor bilgisi. |
| PWA | Ana ekrana ekleme, çevrimdışı arşiv ve analiz, güncelleme bildirimi. |

## Komutlar
```
python -m unittest discover -s tests -v
python scripts/audit_archive.py
python scripts/update_predictions.py --archive-csv archive-audit/source.csv
python scripts/check_ledger.py --base origin/main
python scripts/build_hosting.py --archive-csv archive-audit/source.csv
python scripts/verify_workbook.py
python scripts/quality_gate.py
firebase deploy --only hosting:on-numara --project projelerim-8fecd
```
Otomatik yayın yalnızca main dalından, testler, Excel doğrulaması, kalite kapısı ve canlı arşiv gerileme koruması geçince yapılır; değişmeyen zamanlanmış anlık görüntü yayımlanmaz. Firebase servis hesabı yalnızca GitHub secret olarak (`FIREBASE_SERVICE_ACCOUNT` veya `FIREBASE_SERVICE_ACCOUNT_PROJELERIM_8FECD`) tanımlanır.

Tarihsel kurtarma (yalnızca inceleme çıktısı): Actions → Historical recovery audit → `years` (ör. `2003-2012`).

## Kaynaklar
Lotobak açık veri (CC BY 4.0) https://www.lotobak.com.tr/veri/ ; Lotobak tarihsel arşiv (MPİ türevi); resmî kurallar https://www.millipiyangoonline.com/on-numara/kurallar . Kaynak eşleşmesi bağımsız doğrulama değildir.

## Belgeler
`docs/ON_NUMARA_10_4_PLAN.md` (10.4 planı), `docs/ON_NUMARA_10_2_PLAN.md` (10.2 planı), `docs/ON_NUMARA_10_AUDIT.md`, `_ARCHITECTURE`, `_ROADMAP`, `_DATA_QUALITY`, `_AI_MODELS`, `_BACKTESTING`, `_SECURITY`, `_TEST_REPORT`, `_RELEASE`. Önceki sürüm notları `docs/ON_NUMARA_RELEASE_STATUS.md` içindedir.

## 5–41 araştırma havuzu
Araştırma ve tarihsel çekilişler 1–80 olarak korunur. Yerel deney motoru 10 farklı, sıralı 10 sayılık kümeyi yalnızca 5–41 aralığında üretir; önceki deneyler silinmez. Havuz tercihi sabit bir kolonun teorik kazanma olasılığını artırmaz.
