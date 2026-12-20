# On Numara 10.0 — Yapay zekâ ve makine öğrenmesi

## Politika
- Eğitim yalnızca OFFICIAL_VERIFIED/CROSS_VERIFIED kayıtlarla yapılır; en az 200 kayıt gerekir (`research_integrity.model_gate`).
- Kronolojik 60/20/20 ayrım: eğitim, doğrulama, son test. Hiperparametre yalnızca doğrulama bölümünde seçilir; son test bir kez okunur.
- Özellikler yalnızca hedef tarihten önceki çekilişlerden üretilir (`ml_models.features`).
- Tekdüze referansı Holm düzeltmesinden sonra geçemeyen model başarılı gösterilmez.

## Kayıt (`ml_models.REGISTRY`)
| Model | Durum |
|---|---|
| Tekdüze referans, frekans (Beta düzeltmeli), yakınlık ağırlıklı | Uygulandı; walk-forward'da keşifsel veriyle değerlendiriliyor |
| Lojistik regresyon (saf Python, L2, deterministik SGD, tohum 20261220) | Uygulandı ve sentetik veride test edildi; gerçek veride eğitim kapısı kapalı |
| Random Forest, Gradient Boosting (sklearn), XGBoost, LightGBM, LSTM, GRU, Transformer (torch) | Kütüphaneler projenin bağımlılığı değil; "Kütüphane kurulu değil" olarak raporlanır, taklit edilmez |
| Ensemble | Uygulanmadı |

## Güncel sonuç
Doğrulanmış kayıt sayısı 0 olduğu için hiçbir model eğitilmedi. Keşifsel walk-forward'da frekans ve yakınlık yöntemleri tekdüze referansı geçemedi (bkz. `ON_NUMARA_10_BACKTESTING.md`).
