# On Numara 10.2 — Kapsamlı geliştirme planı (prompt)

Bu belge, 20 Aralık 2026'da canlı site (https://on-numara.web.app/, v10.1.0) ve depo baştan sona incelenerek yazıldı. Hem yapılacak işin tanımıdır (bir geliştiriciye ya da yapay zekâya verilecek "prompt") hem de 10.2.0 sürümünde neyin neden yapıldığının kaydıdır.

## Değişmez kurallar
1. Dürüst çerçeve korunur: hiçbir yöntem kazanma garantisi veya beklenenin (2,75 isabet) üstünde başarı iddiası taşımaz; her yeni ekran bunu açıkça söyler.
2. `data/predictions.json` yalnızca sona eklenir. Kayıtlı kolonlar (21 Aralık 2026 dahil) değiştirilmez, silinmez, yeniden yazılmaz; zincir özeti bozulmaz.
3. Ücretli kaynak, ücretli plan veya ek maliyet yok: GitHub Actions + Firebase Hosting ücretsiz katmanı.
4. Yayın yalnızca main dalından, testler + Excel doğrulaması + kalite kapısı + canlı arşiv koruması geçince.

## Denetimde bulunanlar
| # | Alan | Bulgu | Etki |
|---|---|---|---|
| B1 | Otomasyon | Gece çalışması (`45 1 * * *`) son üç gün 5–5,5 saat gecikmeyle başladı (07:00 UTC civarı). GitHub, saat başı ve buçuktaki zamanlanmış işleri geciktiriyor veya düşürebiliyor. | Çekiliş günü 18:00 kesiminden önce kolonların kaydı tek bir gecikmiş çalışmaya bağlı kalabiliyor. |
| B2 | Otomasyon | Yayın koruması (`guard_release.py`) zamanlanmış çalışmada yalnızca arşiv özeti, sürüm ve çekilişler aynıysa yayını atlıyor; tahmin defteri değişikliğine bakmıyor. | Arşiv değişmeden yeni kolon kaydedilirse canlı site "önizleme" göstermeye devam eder, kayıt yayına çıkmaz. |
| B3 | Otomasyon | Lotobak CSV indirmesi tek denemeli; geçici bir ağ hatası tüm çalışmayı (kolon kaydı dahil) düşürüyor. | Kaçan kayıt ve yayın. |
| B4 | Değiştirilemezlik | Defterin yalnızca sona eklendiği, PR'larda ve yayın öncesinde otomatik olarak denetlenmiyor (yalnızca zincir doğrulanıyor; zincirin tamamı yeniden yazılırsa yakalanmaz). | İlke kod incelemesine bağlı kalıyor. |
| B5 | Kullanım | İstatistik laboratuvarı varsayılan olarak "Doğrulanmış" kapsamla açılıyor; arşivde 0 doğrulanmış kayıt olduğu için ana analiz ekranı boş ısı haritası ve 80 boş satırla geliyor. | Sitenin en çok kullanılan bölümü ilk açılışta işe yaramaz görünüyor. |
| B6 | Kullanım | Çekilişten sonra "tahminler tuttu mu?" sorusunun cevabı sayfanın ortasındaki uzun tabloda; özet kart yok, Genel bakışta hiç görünmüyor. | Ümit'in her çekilişten sonra baktığı bilgi zor bulunuyor. |
| B7 | Kullanım | Kolonları kopyalamanın yolu yok (mobilde 10 sayıyı elle yazmak gerekiyor). Yöntemlerin ortak seçtiği sayılar görünmüyor. | Gereksiz el emeği. |
| B8 | Kullanım | 15 bölümlük uzun sayfada başa dönüş düğmesi yok. | Mobilde uzun kaydırma. |
| B9 | Erişilebilirlik | Kolonlardaki isabet eden sayılar yalnızca renkle ayırt ediliyor. | Ekran okuyucu ve renk körlüğü için bilgi kaybı. |
| B10 | İçerik | Sayfa açıklaması (meta description) "Tahmin … sunmaz" diyor; artık tahmin merkezi var. Paylaşım (Open Graph) etiketleri yok. | Yanlış/eksik tanıtım metni. |
| B11 | Test | B2–B5 davranışları için test yok; tarayıcı testi boş kapsamı varsayılan kabul ediyor. | Gerilemeler fark edilmeden yayına çıkabilir. |

## Öncelikli plan
### Öncelik 1 — Otomasyon ve kayıt güvenilirliği
- Zamanlanmış işleri saat başı/buçuk dışına al (`17 1 * * *`, `37 19 * * 1,5`, `7 21 * * 1,5`) ve çekiliş günü öğlen ek bir güvenlik turu ekle (`17 9 * * 1,5` = İstanbul 12:17, kesimden ~6 saat önce).
- `guard_release`: yayın kararını test edilebilir bir işleve taşı; tahmin defterinin zincir başı veya sürümü değiştiyse zamanlanmış çalışmada da yayınla.
- `audit_archive`: CSV indirmesini 3 deneme ve artan beklemeyle yap.
- `scripts/check_ledger.py`: defter zincirini doğrula ve önceki sürümün (PR tabanı / önceki commit / origin/main) kayıtlarının yeni defterin birebir öneki olduğunu denetle. Testler iş akışında ve yayın öncesinde (push'tan önce) çalıştır.

### Öncelik 1 — Kullanım
- İstatistik laboratuvarı: doğrulanmış kayıt yoksa keşifsel ön kayıtlarla aç, bunu ekranda açıkça yaz; kullanıcı "Doğrulanmış"ı seçerse mevcut boş durum mesajı korunur.
- Tahmin merkezi: "Son değerlendirilen çekiliş" kartları (her yöntemin isabeti, tutan sayılar vurgulu), Genel bakışta tek satırlık özet ve bağlantı.

### Öncelik 2 — Kolaylık ve erişilebilirlik
- Her kolon kartına "Kopyala" düğmesi (pano; izin yoksa metni seçip gösterme yedeği).
- "Yöntemlerin ortak sayıları": sıradaki çekiliş kolonlarında birden çok yöntemin seçtiği sayılar ve kaç yöntemde geçtikleri; "ortaklık olasılığı artırmaz" notuyla.
- Başa dön düğmesi.
- İsabet eden toplara ekran okuyucu metni ve başlık; kolon kartlarına açıklayıcı etiket.
- Meta açıklama düzeltmesi ve Open Graph etiketleri.

### Öncelik 3 — Test, belge, sürüm
- Python testleri: yayın kararı, defterin önek denetimi (değiştirme, silme, araya ekleme, zincirin yeniden yazılması), indirme yeniden denemesi.
- Tarayıcı testi (mobil + masaüstü): varsayılan keşifsel kapsam, boş doğrulanmış kapsam akışı, kopyalama, ortak sayılar, başa dön, isabet metni.
- Sürüm 10.2.0, sürüm notu, README.

## Kapsam dışı (bilerek)
- Aralık 2012–Temmuz 2020 arşiv boşluğu ve bağımsız doğrulama: erişim koşulları uygun kaynak yok (10.0 yol haritasındaki açık işler aynen geçerli).
- Yöntemleri değiştirmek (`tahmin-v1`): kayıtlı kolonlarla karşılaştırılabilirliği bozar; yeni yöntem gerekirse yeni sürüm etiketiyle ayrıca eklenmeli.
- Sayfayı çok sayfalı uygulamaya bölmek: büyük yeniden yazım; çevrimdışı çalışma ve testler yeniden kurulmalı.

## Kabul ölçütleri
- `python -m unittest discover -s tests` ve CI tarayıcı testleri (360 px ve 1280 px) geçer.
- Canlı sitede sürüm v10.2.0 görünür; 21 Aralık 2026 kolonları ve zincir başı değişmemiştir; istatistik laboratuvarı ilk açılışta dolu gelir.
