# On Numara 10.0 — Yol haritası ve kontrol noktaları

| Aşama | Kontrol noktası | Durum (20 Aralık 2026) |
|---|---|---|
| 1 Denetim | `ON_NUMARA_10_AUDIT.md` | Tamam |
| 2 PR #15 | Birleştirildi, canlıda doğrulandı | Tamam |
| 3 Veri arşivi | 2003–Kasım 2012 için 517 kayıt kurtarıldı (tek kaynak) | Kısmi: Aralık 2012–Temmuz 2020 kaynak bulunamadı |
| 3 Doğrulama | Resmî kanıtla durum yükseltme altyapısı | Açık: resmî arşive programla erişilebilen bir kaynak bulunamadı |
| 4 İstatistik/olasılık | `stats_engine.py`, testler | Tamam |
| 5 Monte Carlo/kombinasyon | Web Worker, `combination_engine.py` | Tamam |
| 6 Yapay zekâ | Kayıt, kapı, lojistik regresyon | Altyapı tamam; eğitim veri yetersizliği nedeniyle kapalı |
| 7 Walk-forward | `backtest_engine.py`, sızıntı testi | Tamam (keşifsel veride) |
| 8 Hafıza/otomasyon | Değiştirilemez deney kaydı, kalite kapısı | Tamam |
| 9 Arayüz/PWA | 13 bölüm, güncelleme bildirimi, çevrimdışı | Tamam |
| 10 Güvenlik/test | CSP, yerel API sertleştirme, CI tarayıcı testleri | Tamam |
| 11–12 Yayın/canlı doğrulama | Deploy iş akışı + gerçek tarayıcı kontrolü | Bu PR birleşince |

## Açık işler
1. Aralık 2012–Temmuz 2020 sonuçları: MPİ arşivi veya başka bağımsız, erişim koşulları uygun bir kaynak gerekiyor.
2. Bağımsız doğrulama: aynı kökten (MPİ/Sisal) beslenen siteler bağımsız sayılmaz; resmî sayfa kanıtı ve hash'i ile yükseltme yapacak inceleme süreci kurulmalı.
3. 200 doğrulanmış kayda ulaşılınca model eğitimi ve sklearn tabanlı ağaç modelleri (ücretsiz, isteğe bağlı bağımlılık).
4. Yerel deney geçmişini isteğe bağlı olarak depoya aktarma (manuel, incelemeli).
