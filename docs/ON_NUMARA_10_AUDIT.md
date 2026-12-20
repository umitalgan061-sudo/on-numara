# On Numara 10.0 — Başlangıç denetimi (20 Aralık 2026)

Bu rapor kod, test, iş akışı ve canlı sürüm kanıtına dayanır; yalnızca belge veya PR açıklamasında yazan hiçbir şey tamamlanmış sayılmadı.

## İncelenen kaynaklar
- Depo `umitalgan061-sudo/on-numara`, main `9d10893` (18 Aralık 2026) ve PR #1–#15'in tamamı (hepsi birleştirildi, açık PR yok).
- Kod: `app.py`, `engine.py`, `exporter.py`, `unified_data.py`, `archive_recovery.py`, `pool_research.py`, `research_integrity.py`, `research_queue.py`, `source_evidence.py`, `scripts/`, `data/`, `tests/`, `docs/`, `.github/workflows/`, `firebase.json`, `.firebaserc`.
- Canlı sürüm: https://on-numara.web.app/ gerçek tarayıcıda açıldı (20 Aralık 2026).

## Başlangıç durumu (PR #15 öncesi)
| Alan | Kanıt | Durum |
|---|---|---|
| Arşiv | Canlı `state.json`: 677 kayıt (2002'den 21, 2020-08 sonrası 655 + başlangıç kayıtları), 0 doğrulanmış | Kısmi; 2003–Temmuz 2020 yok |
| Doğrulama | `engine.draws` kanıt altyapısı olmadan hiçbir kaydı OFFICIAL/CROSS_VERIFIED yapmıyor | Bilinçli olarak kapalı |
| Arayüz | Tek sayfa; varsayılan "Doğrulanmış" kapsamda tablo boş, ham JSON blokları, İngilizce durum kodları, "v0.4" etiketi | Kullanılabilirlik sorunlu |
| Hosting derlemesi | `build_hosting.py` HTML'i metin kesip yapıştırarak dönüştürüyordu | Kırılgan |
| İstatistik | Frekans, Wilson aralığı, 5–41 havuzu, bootstrap/entropi/gecikme korelasyonu (`research_integrity.analysis`) | Var |
| Monte Carlo | Yalnızca yerel Python API'si | Web'de yok |
| Backtest | `engine.backtest` yalnızca doğrulanmış veriyle; doğrulanmış veri olmadığı için hiç çalışmıyor | Fiilen boş |
| Model | Eğitim kapısı (`model_gate`) var, model yok | Kapalı |
| Otomasyon | Günlük arşiv denetimi, günlük koşullu yayın, canlı arşiv gerileme koruması, haftalık alternatif kaynak denetimi | Çalışıyor (Actions geçmişi yeşil) |
| PWA | Yok | Yok |

## PR #15 değerlendirmesi
- Değişiklik: mobil öncelikli arayüz, Türkçe durum etiketleri, boş durum, sonuç kontrolü, arşiv sayfalama/CSV, işaretçi tabanlı statik derleme, manifest ve service worker.
- Kanıt: 54 Python testi; GitHub'da Chromium ile 360 px ve 1280 px tarayıcı testleri (yatay taşma, service worker, konsol hatası yok). İlk koşuda tema testinin beklentisi yanlıştı, test düzeltildi.
- Güvenlik: veri işleme değişmedi; tüm dış metinler `textContent` ile yazılıyor; kaynak bağlantıları yalnızca izinli alan adlarına link oluyor.
- Uyum: main ile çakışma yok. 20 Aralık 2026'da birleştirildi (`3d2d379`), Firebase yayını ve canlı doğrulama adımı başarılı; canlı sürüm tarayıcıda v0.6.0 olarak görüldü.
- Eksikleri bu sürümde tamamlandı: güncelleme bildirimi, çevrimdışı uyarısı, önbellek sürüm yönetimi, CSP.

## Bu sürümde kapatılan açıklar
Bkz. `ON_NUMARA_10_RELEASE.md`. Açık kalanlar `ON_NUMARA_10_ROADMAP.md` içinde.
