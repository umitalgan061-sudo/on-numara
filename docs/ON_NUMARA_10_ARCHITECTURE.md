# On Numara 10.0 — Mimari

## İlke
Ücretsiz altyapı: GitHub, GitHub Actions, Firebase Hosting (Spark), SQLite ve yerel Python. Sunucu tarafında çalışan bir Python servisi yoktur; Cloud Functions ücretli plan gerektirdiği için kullanılmaz. Firebase Hosting'de çalışmayan hiçbir Python özelliği web'de çalışıyormuş gibi gösterilmez.

## Bileşenler
| Katman | Dosya | Çalıştığı yer |
|---|---|---|
| Veri toplama | `engine.sync/import_csv`, `archive_recovery.py`, `research_queue.py` | Yerel uygulama, GitHub Actions |
| Veri doğrulama | `engine.draws` (durum atama), `source_evidence.py`, `research_integrity.release_guard`, `scripts/quality_gate.py` | Yerel, Actions |
| İstatistik motoru | `stats_engine.py`, `research_integrity.analysis`, `pool_research.py` | Actions (yayın anında), yerel |
| Olasılık ve kombinasyon | `combination_engine.py`, `engine.probability` | Actions, yerel; etkileşimli kısım tarayıcıda |
| Monte Carlo | `web/mc-worker.js` (tarayıcı, Web Worker, tohumlu sfc32), `engine.simulate`/`pool_research.simulate_pool` (yerel) | Tarayıcı, yerel |
| Backtesting | `backtest_engine.py` | Actions, yerel |
| Makine öğrenmesi | `ml_models.py` (kayıt, eğitim kapısı, saf Python lojistik regresyon) | Kapı açılınca yerel/Actions |
| Araştırma hafızası | `unified_data.record_experiment` → `experiment_registry` (değiştirilemez SQLite tablosu), `research_memory` | Yerel kalıcı; Hosting'de yayın sürümünün kaydı |
| Tahmin merkezi | `prediction_engine.py`, `web/predict.js` (birebir aynı yöntemler), `scripts/update_predictions.py`, `data/predictions.json` (zincirleme SHA-256, yalnızca ekleme) | Actions (kayıt), tarayıcı (kendi kolonların) |
| Excel | `exporter.py` (61 sayfa) | Actions, yerel |
| API | `app.py` (yalnızca 127.0.0.1; anahtar, Host/Origin denetimi, hız sınırı) | Yerel |
| Ön yüz | `index.html` + `web/app.js` | Hosting (statik) ve yerel |
| Otomasyon | `.github/workflows/*` | GitHub Actions |
| Gözlemleme | `state.quality`, Sistem Yönetimi bölümü, Actions kayıtları | Tarayıcı, Actions |

## Veri akışı
1. Actions açık CSV'yi indirir (`audit_archive.py`), tarihsel kayıtları (`data/historical_observations.json`) ekler.
2. `update_predictions.py` sıradaki Pazartesi/Cuma çekilişi için, kayıt saati (İstanbul 18:00) geçmediyse, beş yöntemin kolonlarını yalnızca önceki çekilişlerle seçip deftere ekler ve depoya işler.
3. `build_hosting.py` geçici SQLite'ta tüm motorları çalıştırır, `public/state.json` ve Excel'i üretir.
3. `verify_workbook.py`, `quality_gate.py`, `guard_release.py` geçmezse yayın yapılmaz; değişmeyen zamanlanmış anlık görüntü yayımlanmaz.
4. Firebase yalnızca `projelerim-8fecd` projesindeki `on-numara` hedefine dağıtılır, ardından canlı dosyalar bayt bayt doğrulanır.

## Ağır işlemler
Tarayıcıdaki Monte Carlo ayrı iş parçacığında çalışır, ilerleme bildirir, "Durdur" ile anında sonlandırılır; hata mesajı Türkçedir. Python tarafındaki ağır hesaplar yayın sırasında bir kez yapılır ve veri özeti başına önbelleğe alınır.
