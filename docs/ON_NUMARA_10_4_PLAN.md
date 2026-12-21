# On Numara 10.4 — Sadeleştirme, 10 kolon ve kendini güncelleyen yöntem (prompt)

Ümit'in 21 Aralık 2026 isteği: "Site her seferinde 10 kupon oluştursun, her defasında test etsin, kendi kendini geliştirsin, analizler yapsın; şu anki haliyle anlayamıyorum, kullanılabilir hale gelsin."

## Değişmez kurallar
- Kazanma garantisi yok; her yeni metin bunu korur. "Kendini geliştirme" şansı artırmak değil, yöntemlerin son başarısını izlemektir ve böyle anlatılır.
- `data/predictions.json` yalnızca sona eklenir; 21 Aralık 2026'nın 5 kolonu (tahmin-v1) aynen kalır.
- tahmin-v1'in beş yöntemi değişmez (karşılaştırılabilirlik). Yeni yöntemler tahmin-v2 etiketiyle eklenir.

## Yapılacaklar
1. **10 kolon:** Her çekiliş için 10 yöntem → 10 kolon. Yeni yöntemler: soğuk sayılar, uzun dönem frekansı, tekrar (son çekiliş önce), sıcak + gecikme karışımı, kendini güncelleyen.
2. **Kendini güncelleyen yöntem:** Her hedef çekilişte diğer 9 yöntemi son 30 çekilişte (her biri yalnızca kendinden önceki sonuçları görerek) sınar, en çok tutturanın kolonunu kullanır; seçimi deftere `chosen` alanıyla yazılır. Python ve tarayıcıda birebir aynı sonuç.
3. **Her çekilişte test:** Kayıtlı kolonlar sonuçla karşılaştırılır; 10 yöntem her yayında son 200 çekilişte yeniden denenir (geriye dönük test).
4. **Çekiliş raporu:** Son çekilişi düz Türkçe anlatan otomatik rapor: 5–41'e düşen sayılar, kayıtlı kolonların sonucu (yoksa geriye dönük deneme), son 30 çekilişin en sık/en az çıkanları, en uzun bekleyen sayı, canlı karne, yeniden test sonucu, kendini güncelleyen yöntemin seçimi.
5. **Sade görünüm:** Menüde yalnızca Genel Bakış, Çekiliş Raporu, 10 Kolon, Sonuç Kontrolü, Arşiv, Nasıl Kullanılır?, Hakkında. İstatistik laboratuvarı, Monte Carlo, kombinasyon, backtesting, yapay zekâ, hafıza, Excel, veri doğrulama ve sistem "Gelişmiş analizler" düğmesinin arkasında; seçim cihazda hatırlanır, doğrudan bağlantıyla açılınca kendiliğinden görünür.
6. **Açıklamalar:** Her kolonun altında yönteminin bir cümlelik açıklaması; "Nasıl kullanılır?" bölümünde adımlar, terimler sözlüğü ve yöntemler; tablo başlıkları düz dille (ör. "Ortalama tutan", "İkramiye alan sonuç").

## Kabul ölçütleri
- Python ve tarayıcı kolonları, geriye dönük test ve kendini güncelleyen seçim birebir aynı (testli).
- Tarayıcı testi: sade görünümde gelişmiş bölümler gizli, rapor ve yardım görünür; düğmeyle gelişmiş bölümler açılır ve eski testlerin tamamı geçer; axe ciddi/kritik bulgu yok.
- Canlıda v10.4.0; 21 Aralık kayıtları değişmemiş; 25 Aralık'tan itibaren 10 kolon kaydedilir.
