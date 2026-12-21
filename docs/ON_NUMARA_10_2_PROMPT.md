# On Numara 10.2 — Geliştirme promptu

Bu prompt, 10.1 canlıdayken (20 Aralık 2026) sitenin zayıf kalan yerlerine bakılarak yazıldı ve aynı sürümde uygulandı.

## Rol ve sınırlar
On Numara deposunda çalışan bir geliştiricisin. Ücretli servis kullanma, Firebase projesini (`projelerim-8fecd`) ve hedefini (`on-numara`) değiştirme, mevcut arşivi ve tahmin defterini silme ya da düzenleme, doğrulanmamış veriyi doğrulanmış gösterme, kazanma garantisi verme. Her değişiklik testle gelir; testleri geçmeyen hiçbir şey canlıya çıkmaz.

## Hedefler
1. **Kolon kaydı asla kaçmasın.** Açık CSV kaynağına ulaşılamazsa, sıradaki çekilişin kolonları canlı sitedeki son arşiv kopyasıyla (state.json) yine de 18:00'den önce kaydedilsin. Bu durumda yayın yapılmaz, yalnızca defter güncellenir.
2. **Kaçan kayıtlar gizlenmesin.** Defterin başladığı tarihten sonra kolonu olmayan her çekiliş günü "kayıt yok" olarak listelensin.
3. **Ortak kolon.** Dört istatistiksel yöntemin (sıcak, eğilim, gecikme, dengeli) en çok seçtiği on sayıdan oluşan altıncı bir kolon eklensin; tarayıcıdaki eşi Python ile birebir aynı sonucu versin.
4. **Sonuç ilk bakışta görünsün.** Genel Bakış'ta son çekiliş için kayıtlı kolonların kaç sayı tuttuğu gösterilsin; kolon yoksa sıradaki çekilişin kolonlarına yönlendirsin.
5. **Kolonlar kolay kullanılsın.** Her kolonda "Kopyala" düğmesi olsun; kayıtlı tahminler ve "Kolonlarım" CSV olarak indirilebilsin.
6. **Sistem durumu açık olsun.** Sistem Yönetimi bölümü son otomatik güncellemeyi, sıradaki otomatik güncelleme saatlerini, defterdeki kayıt sayısını ve zincir doğrulamasını göstersin.
7. **Erişilebilirlik ölçülsün.** axe-core denetimi testlere eklensin; ciddi ve kritik bulgu kalmasın.

## Kabul ölçütleri
- Python ve tarayıcı yöntemleri altı yöntemin hepsinde aynı kolonları üretir (otomatik test).
- Kaynak düşükken iş akışı kolonları kaydeder, yayın adımını atlar ve kırmızı biter.
- Kaçan çekiliş günleri state.json ve arayüzde görünür.
- Telefon (360 px) ve masaüstü (1280 px) tarayıcı testleri yeni öğeleri kapsar ve geçer; axe ciddi/kritik bulgu bildirmez.
- Excel ve dokümanlar yeni durumu anlatır; sürüm 10.2.0.
