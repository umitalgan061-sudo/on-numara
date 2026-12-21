# On Numara 10.2 — Sürüm notu

Sürüm etiketi: 10.2.0. Yöntem sürümü: tahmin-v2. Geliştirme promptu: `ON_NUMARA_10_2_PROMPT.md`.

## 10.2'de eklenenler
- Ortak kolon: dört istatistiksel yöntemin en çok seçtiği on sayı (eşitlikte son 100 çekiliş sıklığı). Tarayıcıdaki eşiyle birebir aynı.
- Kaynak erişilemezse kolonlar canlı sitedeki son arşiv kopyasıyla kaydedilir; yayın atlanır ve iş akışı hata verir.
- Kolonu çekilişten önce kaydedilemeyen çekilişler state.json ve arayüzde listelenir.
- Genel Bakış'ta son çekilişin tahmin karnesi; kolonlarda Kopyala düğmesi; kayıtlar ve Kolonlarım için CSV.
- Sistem Yönetimi'nde otomatik güncelleme takvimi, sıradaki güncelleme ve kayıt defteri zinciri.
- CI'da axe-core erişilebilirlik denetimi.

# On Numara 10.1 — Sürüm notu

Sürüm etiketi: 10.1.0. Yöntem sürümü: tahmin-v1.

## 10.1'de eklenenler
- Tahmin merkezi: 5–41 aralığından beş yöntemle (sıcak, eğilim, gecikme, dengeli karma, rastgele kontrol) 10 sayılık kolonlar.
- Kolonlar her çekilişten önce (İstanbul 18:00'e kadar) `data/predictions.json` defterine yazılır; her kayıt bir öncekinin özetini taşır, değiştirilirse veya silinirse doğrulama durur.
- Çekiliş sonrası her kolonun isabeti, ikramiye kademesi ve yöntemlerin canlı karnesi; son 200 çekilişte geriye dönük karne ve Holm düzeltmeli test.
- Tarayıcıda istenen aralıkla kolon üretme, cihazda saklama, sonuç gelince otomatik değerlendirme, aralığı geçmişte deneme ve herhangi bir kolonu geçmiş çekilişlerde analiz etme.
- Verinin Pazartesi ve Cuma akşamı iki kez ve her gece otomatik çekilmesi.
- Excel 59 → 61 sayfa (Tahmin_Kayitlari, Tahmin_Geriye_Donuk).

# On Numara 10.0 — Sürüm notu

Sürüm etiketi: 10.0.0. Veri yeniden üretilebilir; yöntem sürümleri: stats-v1, combination-v1, walk-forward-v1, ai-lab-v1.

## Eklenenler
- 2003–Kasım 2012 arasından 517 tarihsel çekiliş (tek kaynak, incelemeli içe aktarım).
- İstatistik motoru, kombinasyon motoru, walk-forward backtesting, yapay zekâ kaydı ve eğitim kapısı, değiştirilemez deney kaydı, veri kalitesi özeti.
- Tarayıcıda Web Worker ile 25 milyona kadar Monte Carlo, tohum, ilerleme, iptal, deney geçmişi.
- 13 bölümlük arayüz: Genel Bakış, Sonuç kontrolü, Çekiliş Arşivi, İstatistik Laboratuvarı, 5–41 Araştırma Merkezi, Yapay Zekâ Laboratuvarı, Monte Carlo, Kombinasyon Motoru, Backtesting, Araştırma Hafızası, Excel ve Raporlar, Veri Doğrulama, Sistem Yönetimi.
- PWA: güncelleme bildirimi, çevrimdışı uyarısı, sürümlü önbellek ve eski önbelleklerin temizlenmesi.
- Excel 43 → 59 sayfa, rapor bilgisi, açıklamalar, grafikler.
- Yayın öncesi kalite kapısı, genişletilmiş CI tarayıcı testleri, CSP ve yerel API sertleştirmesi.

## Değişmeyenler
Mevcut kayıtlar, durumlar, 5–41 havuzu ve önceki deneyler korunur; hiçbir kayıt silinmedi veya doğrulanmış olarak gösterilmedi.

## Tamamlanmayanlar
Bkz. `ON_NUMARA_10_ROADMAP.md`.
