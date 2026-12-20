# On Numara 10.0 — Test raporu

Kaynak: yerel çalıştırma (20 Aralık 2026) ve GitHub Actions "Tests and hosting build" iş akışı. Başarısız testler gizlenmez; CI geçmişi Actions sekmesindedir.

## Birim ve entegrasyon testleri (71)
| Grup | Dosya | Kapsam |
|---|---|---|
| Olasılık ve istatistik | `test_research_engines.py` | Hipergeometrik dağılımlar, ki-kare kalibrasyonu (150 adil simülasyonda ortalama ≈ 79), Beta/ki-kare fonksiyonları, Holm, Bayes aralıkları, 22 farklı sayı ve 1–80 aralık koruması |
| Kombinasyon | `test_research_engines.py` | Tek kolon olasılıklarının toplamı 1, sistem kolon sayımları C(n,10), beklenen değer doğrusallığı, geçersiz girdi reddi |
| Backtesting | `test_research_engines.py` | Gelecek sızıntısı yok, aynı tarih koruması, kesin tekdüze referans, adil veride başarı iddiası yok, tekrarlanabilir kimlik |
| Yapay zekâ | `test_research_engines.py` | Doğrulanmış veri yokken eğitim yok, lojistik regresyon sentetik sinyali öğreniyor, geçmiş-yalnız özellikler |
| Araştırma hafızası | `test_research_engines.py` | Deney kaydı güncellenemez ve silinemez |
| Yerel API güvenliği | `test_local_api.py` | Host/Origin denetimi, hız sınırı |
| Statik sayfa | `test_static_page.py` | Yerel araçların ve anahtarın Hosting'den çıkarılması, bozuk işaretçide derlemenin durması, uyarı metinleri, PWA dosyaları |
| Önceki testler | `test_engine.py`, `test_pool.py`, `test_integrity.py`, `test_unified_data.py`, `test_recovery.py`, `test_research_queue.py`, `test_source_evidence.py`, `test_hosting_build.py` | Veri bütünlüğü, arşiv gerileme koruması, 5–41 havuzu, Excel (59 sayfa), kuyruk, kaynak denetimi |

## Derleme kontrolleri
- `verify_workbook.py`: Excel arşiv satırları `state.json` ile birebir.
- `quality_gate.py`: zorunlu alanlar, yinelenen/gelecek tarih yok, yapısal geçerlilik, çelişkili kayıtta sayı gösterilmemesi, doğrulanmış sayısı, olasılık toplamı, eğitim kapısı.

## Gerçek tarayıcı testleri (CI, Chromium)
360 × 780 ve 1280 × 900 görünümlerde: 80 satırlık analiz tablosu, 26 dönem seçeneği, boş durum ve keşifsel geçiş, sonuç kontrolü (10/10 ve hatalı girdi), arşiv araması ve telefonda kart görünümü, istatistik/YZ/backtest/hafıza bölümlerinin çizilmesi, özel aralık, kombinasyon motoru (12 sayı → 66 kolon), Web Worker Monte Carlo (100 bin deneme tamamlanır, 25 milyonluk çalışma durdurulur), tema, yatay taşma olmaması, service worker kaydı, CSP altında konsol hatası olmaması. Ekran görüntüleri `browser-screenshots` artefaktında.

## Test edilemeyenler
- Gerçek telefon cihazı ve iOS Safari.
- Firebase'in HTTP başlıkları yalnızca canlıda geçerlidir; CI aynı CSP'yi meta etiketiyle uygular.
- Erişilebilirlik için otomatik denetim aracı (axe vb.) bağımlılık olarak eklenmedi; etiketler, klavye odağı ve ARIA öznitelikleri elle gözden geçirildi.
