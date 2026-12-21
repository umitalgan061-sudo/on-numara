# On Numara 10.6 — Sürüm notu (A'dan Z'ye denetim)\n\nSürüm etiketi: 10.6.0. İstemci girişleri tam sayı olarak doğrulanır; CSV dışa aktarımları UTF-8 BOM, noktalı virgül, CRLF ve formül enjeksiyonu kaçışı kullanır; tam arşiv dışa aktarımı çelişkili/boş kayıtları korur. JSON/Excel için kalıcı Hosting rotaları ve doğru MIME/indirme başlıkları tanımlanır. Çevrimdışı SW yedek yanıtı açıkça işaretlenir. Gelişmiş analiz düğmesi `aria-expanded` ve `aria-controls` ile eşlenir; istatistiksel seçim yanlılığı, nadir Monte Carlo olayı ve sorumlu oyun uyarıları netleştirilir. robots.txt, sitemap, canonical ve paylaşım meta etiketleri eklenir.\n\n# On Numara 10.5 — Sürüm notu (A'dan Z'ye denetim)

Sürüm etiketi: 10.5.0. Canlı site 21 Aralık 2026'da telefon ve masaüstü genişliğinde bölüm bölüm denendi.

- Yeni yöntemler bir sonraki çekilişe de kaydedilir: bir çekiliş için yalnızca bazı yöntemlerin kolonu varsa, eksik yöntemlerin kolonları kesim saatinden (İstanbul 18:00) önce defterin sonuna eklenir. Eski kayıtlar değişmez.
- Bağlantıyla açılan bölüm (ör. `#tahmin`) veri yüklendikten sonra doğru yere kaydırılır; önceden sayfa yanlış bölümde kalıyordu.
- Sıradaki çekiliş satırı kolon sayısını ve kolonlar farklı zamanlarda kaydedildiyse her iki kayıt zamanını gösterir.
- Metin düzeltmeleri: "Ayrıntılar 10 Kolon bölümünde", canlı karnede "İkramiye alan sonuç".

# On Numara 10.4 — Sürüm notu

Sürüm etiketi: 10.4.0. Yöntem sürümleri: tahmin-v1 (ilk beş yöntem, değişmedi) ve tahmin-v2 (yeni beş yöntem). Plan: `ON_NUMARA_10_4_PLAN.md`.

- Her çekiliş için 10 kolon: soğuk sayılar, uzun dönem, tekrar, sıcak + gecikme karışımı ve kendini güncelleyen yöntem eklendi.
- Kendini güncelleyen yöntem diğer 9 yöntemi son 30 çekilişte sınar ve en çok tutturanı izler; seçimi deftere yazılır ve ekranda açıklanır.
- Otomatik çekiliş raporu: son çekilişin düz Türkçe özeti, kolonların sonucu, sık/az çıkanlar, en uzun bekleyen sayı, canlı karne ve yeniden test.
- Sade görünüm: gelişmiş analizler tek düğmenin arkasında; "Nasıl kullanılır?" bölümü, terimler sözlüğü, her kolonda yöntem açıklaması, düz dilli tablo başlıkları.
- 21 Aralık 2026 kayıtları (5 kolon, tahmin-v1) aynen korunur; 10 kolon bir sonraki kayıttan itibaren.

# On Numara 10.3 — Sürüm notu

Sürüm etiketi: 10.3.1 (10.3.1: çekiliş günü sonuç gelmeden o günü eksik saymaz). Yöntem sürümü değişmedi (tahmin-v1). Geliştirme promptu: `ON_NUMARA_10_3_PROMPT.md`.

## 10.3'te eklenenler
- Açık CSV düşükse kolonlar canlı sitedeki son arşiv kopyasıyla kaydedilir; yayın atlanır ve iş akışı hata verir.
- Kolonu çekilişten önce kaydedilemeyen çekilişler state.json ve arayüzde listelenir.
- Kayıtlı tahminler ve Kolonlarım için CSV.
- Sistem Yönetimi'nde otomatik güncelleme takvimi, sıradaki çalışma ve kayıt defteri zinciri.
- axe-core erişilebilirlik denetimi; soluk top kontrastı, ısı haritası renk kontrastı (metin rengi WCAG'e göre seçilir), ısı haritası düğmelerinin erişilebilir adı ve kaydırılan tabloların klavye erişimi düzeltildi.

# On Numara 10.2 — Sürüm notu

Sürüm etiketi: 10.2.0. Yöntem sürümü değişmedi: tahmin-v1 (kayıtlı kolonlarla karşılaştırılabilirlik korunur). Plan ve bulgular: `ON_NUMARA_10_2_PLAN.md`.

## Otomasyon ve kayıt güvenilirliği
- Zamanlanmış çalışmalar saat başı ve buçuk dışına alındı (GitHub bu saatlerdeki işleri geciktiriyor; gece işi 5 saate kadar gecikmişti) ve Pazartesi/Cuma öğlen (İstanbul 12:17) kolon kaydı için ek güvenlik turu eklendi.
- Zamanlanmış çalışmada arşiv değişmese de yeni tahmin kaydı varsa site yeniden yayınlanır (önceden kayıt canlıya çıkmayabiliyordu).
- Lotobak CSV indirmesi 3 deneme ve artan bekleme ile yapılır.
- `scripts/check_ledger.py`: tahmin defterinin yalnızca sona eklendiğini PR'larda, her push'ta ve defter yayına itilmeden önce denetler; mevcut kayıtlardan biri değişir, silinir ya da zincir baştan yazılırsa iş durur.

## Arayüz
- İstatistik laboratuvarı, doğrulanmış kayıt yokken boş açılmak yerine keşifsel ön kayıtlarla açılır ve bunu ekranda söyler.
- Tahmin merkezi: "Son değerlendirilen çekiliş" kartları (her yöntemin kaç sayı tutturduğu, tutan sayılar vurgulu), Genel bakışta tek satırlık özet.
- Her kolon kartında "Kopyala" düğmesi.
- Yöntemlerin ortak seçtiği sayılar, ortaklığın olasılığı artırmadığı notuyla.
- Başa dön düğmesi; tutan sayılar renge ek olarak çerçeve ve ekran okuyucu etiketiyle ayırt edilir.
- Sayfa açıklaması düzeltildi, paylaşım (Open Graph) etiketleri eklendi.

## Değişmeyenler
`data/predictions.json` içindeki kayıtlar (21 Aralık 2026 kolonları dahil) aynen korunur; yöntemler, 5–41 havuzu ve arşiv kayıtları değişmedi.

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
