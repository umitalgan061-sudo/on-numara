# On Numara 10.0 — Walk-forward backtesting

## Yöntem (`backtest_engine.py`, sürüm walk-forward-v1)
- Pencereler: genişleyen (en az 30 eğitim kaydı), kayan 30, kayan 100.
- Her hedefte eğitim yalnızca daha önceki tarihli çekilişlerdir; aynı veya sonraki tarih bulunursa çalışma durur (sızıntı koruması).
- Her yöntem 80 sayının dahil olma olasılığını verir. Ölçütler: Brier puanı ve log kaybı (80 sayı üzerinden), en yüksek olasılıklı 10 sayının isabeti.
- Tekdüze referans kesindir: her sayı 22/80, beklenen isabet 2,75.
- Testler: isabet için z testi, Brier farkı için eşleştirilmiş fark testi; tüm pencere × yöntem × ölçüt testlerine Holm düzeltmesi.
- Sonuçlar deney kaydına değiştirilemez biçimde yazılır; aynı veri ve parametreler aynı kimliği üretir. Başarısız sonuçlar da saklanır.

## Testler
- `test_no_future_leakage`: son çekilişi değiştirmek önceki hedeflerin puanlarını değiştirmez.
- `test_leakage_guard_rejects_duplicate_dates`, `test_uniform_reference_exact`, `test_run_corrects_and_does_not_claim_success_on_fair_data`.

## Sonuç
Doğrulanmış veri olmadığından resmî backtest çalıştırılmaz. Keşifsel veride (tek kaynaklı ön kayıtlar) frekans ve yakınlık yöntemlerinin Brier puanı tekdüze referanstan kötüdür; hiçbir yöntem düzeltmeden sonra referansı geçmedi. Canlı değerler sitedeki Backtesting bölümünde ve Excel'deki `Walk_Forward` sayfasındadır.
