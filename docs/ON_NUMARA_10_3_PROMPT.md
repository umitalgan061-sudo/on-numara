# On Numara 10.3 — Geliştirme promptu

Bu prompt, 10.2 canlıya alınırken (21 Aralık 2026) sitenin hâlâ zayıf kalan yerlerine bakılarak yazıldı ve aynı sürümde uygulandı. 10.2'de gelen son tahmin sonucu, kopyalama ve ortak sayılar burada tekrar edilmez.

## Rol ve sınırlar
On Numara deposunda çalışan bir geliştiricisin. Ücretli servis kullanma, Firebase projesini (`projelerim-8fecd`) ve hedefini (`on-numara`) değiştirme, mevcut arşivi ve tahmin defterini silme ya da düzenleme, doğrulanmamış veriyi doğrulanmış gösterme, kazanma garantisi verme. Her değişiklik testle gelir; testleri geçmeyen hiçbir şey canlıya çıkmaz.

## Hedefler
1. **Kolon kaydı asla kaçmasın.** Açık CSV kaynağına ulaşılamazsa, sıradaki çekilişin kolonları canlı sitedeki son arşiv kopyasıyla (state.json) yine de 18:00'den önce kaydedilsin. Bu durumda yayın yapılmaz, yalnızca defter güncellenir ve iş akışı kırmızı biter ki sorun görülsün.
2. **Kaçan kayıtlar gizlenmesin.** Defterin başladığı tarihten sonra kolonu olmayan her çekiliş "kaydedilemeyen çekiliş" olarak listelensin; karneye girmediği söylensin.
3. **Kayıtlar dışarı alınabilsin.** Kayıtlı tahminler ve "Kolonlarım" CSV olarak indirilebilsin.
4. **Sistem durumu açık olsun.** Sistem Yönetimi son otomatik güncellemeyi, otomatik güncelleme takvimini, sıradaki çalışmayı, defterdeki kolon sayısını ve zincir doğrulamasını göstersin.
5. **Erişilebilirlik ölçülsün ve düzeltilsin.** axe-core denetimi gerçek tarayıcı testine eklensin (WCAG 2.1 A/AA); ciddi ve kritik bulgular yayını durdursun. Bulunan kontrast, erişilebilir ad ve klavye erişimi sorunları giderilsin.

## Kabul ölçütleri
- Kaynak düşükken iş akışı kolonları state.json ile kaydeder, yayın adımlarını atlar ve hata verir (birim testi: `--state-url` ile kayıt).
- Kaçan çekilişler state.json'da (`predictions.missed`) ve arayüzde görünür (birim testi).
- Telefon (360 px) ve masaüstü (1280 px) tarayıcı testleri yeni öğeleri kapsar; axe ciddi/kritik bulgu bildirmez.
- Defter ve yöntem sürümü (tahmin-v1) değişmez; 21 Aralık kolonları aynen kalır. Sürüm 10.3.0.
