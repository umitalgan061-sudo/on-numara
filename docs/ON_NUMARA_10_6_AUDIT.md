# On Numara 10.6 — Teknik Denetim ve Düzeltme Raporu

**Denetim tarihi:** 21 Aralık 2026  
**İncelenen canlı adres:** https://on-numara.web.app/  
**Depo:** https://github.com/umitalgan061-sudo/on-numara  
**Değişiklik dalı:** `audit/on-numara-10-6-hardening`  
**PR:** https://github.com/umitalgan061-sudo/on-numara/pull/26 (merged)  
**Firebase Hosting sürümü:** `70a4da62a66d55a3`

## Yönetici özeti

Kaynak depo, yayın derleyicisi, veri/istatistik motorları, arşiv ve tahmin defteri, Firebase Hosting yapılandırması ve GitHub Actions test akışı incelendi. Önceki kaynakta iki önemli indirme yolu uyumsuzluğu, sayısal giriş ayrıştırma zafiyeti ve CSV dışa aktarma tutarsızlıkları tespit edildi; bunlar 10.6 dalında giderildi. Erişilebilirlik tarafında 26 tablonun tamamına ekran okuyucu açıklaması eklendi; gelişmiş analiz düğmesi durum bilgileri ve eksik menü bağlantıları tamamlandı. İstatistik motoru hipergeometrik dağılım, Wilson aralığı, Holm düzeltmesi ve kronolojik geriye dönük test kullanıyor; Monte Carlo ve adaptif yöntem açıklamalarındaki aşırı yorum riski azaltıldı. Arşivde resmî doğrulanmış veri bulunmadığından AI eğitim kapısının kapalı olması doğru davranış; site bu sınırlılığı kullanıcıya açıklamalı. PR #26 ana dala squash-merge edildi (commit `b6c82ab5af779e0619d8f98819ae1587e31a43e9`) ve Firebase Hosting canlı sürümü `70a4da62a66d55a3` başarıyla yayımlandı. Deploy sonrası CI; ana sayfayı, state.json veri özeti/hash ve tahmin zincir başını, JS/PWA varlıklarının bayt eşitliğini ve XLSX dosyasının bayt eşitliğini canlıdan doğruladı. Bu doğrulama `/api/state` ve `/excel` takma yollarının gerçek HTTP status/MIME/Content-Disposition başlıklarını kapsamıyor; bunlar Hosting yapılandırma testiyle doğrulandı, canlı uç yanıtı bu oturumda ayrıca okunamadı. Safari/iOS, Firefox/Edge, gerçek cihaz, Lighthouse ve canlı ağ başlıkları bu denetim oturumunda doğrudan doğrulanamadı.

## Önem sırasına göre bulgular

| ID | Önem | Kategori | Bulgu | Durum |
|---|---|---|---|---|
| ON-001 | Yüksek | Dağıtım / İndirme | `/api/state` ve `/excel` yolları statik dosya adlarıyla uyumsuzdu. | 10.6 dalında Hosting rewrite ve MIME/indirme başlığı eklendi |
| ON-002 | Yüksek | İşlev / Girdi doğrulama | Sayısal girişlerde rakam dışı karakter ayırıcı kabul edildiği için metin/ondalık girdi sessizce farklı sayılara dönüşebiliyordu. | 10.6 dalında katı ayrıştırma eklendi |
| ON-003 | Yüksek | Veri dışa aktarma / Güvenlik | Arşiv CSV'si sayısız/çelişkili kayıtları dışarıda bırakıyor; diğer CSV'lerde virgül ayracı Excel bölgesel ayarları ve formül enjeksiyonu riski doğuruyordu. | Tam kayıt, BOM, noktalı virgül, CRLF ve formül kaçışı eklendi |
| ON-004 | Yüksek | Erişilebilirlik | Gelişmiş analiz düğmesinde açık/kapalı durumunu ekran okuyucuya bildiren `aria-expanded` ve kontrol ilişkisi yoktu. | 10.6 dalında eklendi |
| ON-005 | Yüksek | PWA / Hata durumu | Çevrimdışı durum yalnızca `navigator.onLine` ile belirleniyordu; çevrimiçi görünüp istek başarısız olduğunda Service Worker'ın önbellek yanıtı ayırt edilemiyordu. | 10.6 dalında önbellek yanıt işareti eklendi |
| ON-006 | Orta | Erişilebilirlik | 26 tablo bulundu; önce yalnızca 2'sinde `caption` vardı. | 10.6 dalında tüm tablolara caption eklendi; th scope korunuyor |
| ON-007 | Orta | Erişilebilirlik / Navigasyon | Sayı frekansları ve dağılım/test bölümleri menüden doğrudan bulunamıyordu. | 10.6 dalında bağlantılar eklendi |
| ON-008 | Orta | JavaScript kapalı / Kullanılabilirlik | `noscript` açıklaması yoktu; JS devre dışıyken sayfanın işlevsiz kalma nedeni açıklanmıyordu. | 10.6 dalında açıklama ve veri indirme bağlantıları eklendi |
| ON-009 | Orta | İstatistiksel dürüstlük | Monte Carlo'da Wilson aralığına düşmeyi genel “teoriyle uyum” sonucu gibi okumak mümkündü; nadir 10/10 olayda sıfır gözlem yanlış anlaşılabilirdi. | 10.6 dalında yorum metni sınırlandırıldı |
| ON-010 | Orta | İstatistiksel dürüstlük | Son 30 çekilişte en iyi görünen yöntemi seçmek seçim yanlılığı ve ortalamaya dönüş riski taşır. | 10.6 dalında açıklama ve “en yüksek tekil isabet” dili eklendi |
| ON-011 | Orta | İstatistiksel araştırma | 44 ardışık havuzun sonradan seçilmiş aralıklar olması p-hacking/çoklu karşılaştırma riski taşır. | UI'da keşifsel kullanım açık; 10.6 metninde düzeltme/p-değeri olmadığını açıkça belirtme eklendi |
| ON-012 | Orta | Kanıt bütünlüğü | Hash-zincirli kayıt tek başına harici zaman damgası ya da bağımsız dijital imza değildir. | 10.6 metninde iddia sınırı açıklandı |
| ON-013 | Orta | SEO | Canonical, og:url, Twitter kartı, robots meta ve sitemap/robots dosyaları eksikti. | 10.6 dalında meta ve build çıktıları eklendi |
| ON-014 | Orta | Gizlilik | Tarayıcıda saklanan tema, kolon ve simülasyon kayıtları için açıklama yoktu. | 10.6 dalında localStorage açıklaması eklendi |
| ON-015 | Orta | Sorumlu oyun / Kaynak | Sorumlu oyun desteğine doğrudan yönlendirme ve dışa aktarımlarda veri kaynağı atfı yeterince görünür değildi. | 10.6 dalında YEDAM 115 ve Lotobak CC BY 4.0 atfı eklendi |
| ON-016 | Düşük | İçerik doğruluğu | Web sürümünde olmayan yerel uygulama işlemlerinin varlığı sayfada yanlış anlaşılabilirdi. | 10.6 dalında web sürümünün sınırı açıklandı |
| ON-017 | Düşük | Sürüm bilgisi | Statik ilk HTML'de sürüm alanı `v—` idi. | 10.6 dalında başlangıç sürümü v10.6.0 yapıldı |
| ON-018 | Doğrulanmalı | Dış veri kaynağı | Otomatik kaynak denetiminde Lotobil sayfası 404 döndürdü; kaynak politikası doğrulanmadığı için kayıtlar doğrulanmışa yükseltilmedi. | Kaynak kayıtları güvenli biçimde doğrulanmamış kaldı |

## Ayrıntılı bulgular

### ON-001 — JSON ve Excel indirme rotaları

- **Önem / Kategori:** Yüksek · Dağıtım / İndirme
- **Konum:** `/api/state`, `/excel`; `index.html`, `web/app.js`, `firebase.json`.
- **Yeniden üretme:** Web sürümünde JSON/Excel bağlantısını aç; statik istemcinin `state.json` ve `On_Numara_Master_Database.xlsx` dosyalarına yaptığı çağrılarla HTML'deki legacy yolları karşılaştır.
- **Beklenen:** Her iki bağlantı da geçerli dosyayı doğru MIME ve indirme adıyla sunmalı; istemci veri yükleme yolu ile indir bağlantısı tutarlı olmalı.
- **Gözlenen:** İstemci statik modda `state.json` ve XLSX dosyasını kullanırken HTML bağlantıları `/api/state` ve `/excel` adreslerine işaret ediyordu. Kullanıcının bildirdiği /api/state 4xx durumu bu uyumsuzlukla tutarlıdır; bu oturumda canlı HTTP yanıtı bağımsız olarak tekrar alınamadı.
- **Kanıt:** `web/app.js` static mode fetch ve bağlantı ataması; `index.html` legacy href; ilk Firebase yapılandırması rewrite içermiyordu.
- **Düzeltme:** 10.6 dalında iki Hosting rewrite, JSON/XLSX Content-Type, Content-Disposition ve no-cache başlıkları eklendi. Birim testleri bu ayarları kontrol ediyor.
- **Doğrulama sınırı:** Canlı dağıtım sonrası gerçek status code, Content-Length, indirme dosyası ve Excel açılışı tekrar kontrol edilmeli.

### ON-002 — Sayı listesi girişleri

- **Önem / Kategori:** Yüksek · İşlev / Girdi doğrulama
- **Konum:** Sonuç Kontrolü, kaydedilmiş kolon ayrıştırıcısı, Monte Carlo, sistem kombinasyon motoru.
- **Yeniden üretme:** `1.5 2 3 ...`, harf içeren dizi veya rastgele ayraç gir.
- **Beklenen:** Yalnızca tam sayılar kabul edilmeli; harf/ondalık ve geçersiz karakterler anlaşılır hata vermeli.
- **Gözlenen:** Eski `split(/[^0-9]+/)` ayrıştırması noktayı ve harfleri ayırıcı sayıp girilen diziyi farklı sayılara dönüştürebiliyordu.
- **Kanıt:** Eski ve yeni `web/app.js` ayrıştırma kodu; yeni Playwright regresyon testi.
- **Düzeltme:** 10.6 dalında ortak `parseNumberList` ve güvenli tam sayı alanı eklendi. Nokta/harf içeren liste reddediliyor.

### ON-003 — CSV kapsamı, Excel uyumu ve formül enjeksiyonu

- **Önem / Kategori:** Yüksek · Veri dışa aktarma / Güvenlik
- **Konum:** Arşivi CSV, kayıtları CSV, kolonlarımı CSV, sonuçları CSV, sistem kolonları CSV.
- **Yeniden üretme:** Her CSV düğmesini ayrı çalıştır; dosyayı Türkçe bölgesel ayarlı Excel'de aç; `=`, `+`, `-`, `@` ile başlayan alanları kontrol et.
- **Beklenen:** Tüm seçilen kayıtlar korunmalı; Türkçe Excel'de sütunlar ayrılmalı; hücreler formül olarak yürütülmemeli; veri kaynağı ve lisans atfı korunmalı.
- **Gözlenen:** Arşiv dışa aktarımı sayı listesi boş olan kayıtları filtreliyordu; virgül ayracı Excel yerel ayarlarında sütun ayrımı riskini artırıyordu. Eski CSV kaçışı vardı fakat başlangıç boşluk/kontrol karakterlerinden sonra gelen formül karakterlerini engellemiyordu.
- **Kanıt:** Önceki `csvall` filtresi ve CSV yardımcıları.
- **Düzeltme:** 10.6'da tüm arşiv kayıtları dışa aktarılır; BOM + noktalı virgül + CRLF, formül kaçışı ve Lotobak CC BY 4.0 atıf sütunu kullanılır.
- **Doğrulama sınırı:** Gerçek Excel masaüstü / iOS Numbers açılışı dağıtım sonrasında manuel doğrulanmalı.

### ON-004 — Gelişmiş analizler erişilebilir durumu

- **Önem / Kategori:** Yüksek · WCAG
- **Konum:** `#advtoggle`, `#advanced-sections`.
- **Yeniden üretme:** Klavyeyle düğmeye gel, Enter/Space ile açıp kapat; ekran okuyucuyla durumunu dinle.
- **Beklenen:** Düğme doğal buton klavye davranışını korumalı, `aria-expanded` açık/kapalı durumunu ve `aria-controls` hedefi göstermeli.
- **Gözlenen:** Eski düğmede yalnızca `aria-pressed` vardı; disclosure kontrol durumu açıkça ifade edilmiyordu.
- **Kanıt:** Eski ve yeni HTML/JS; genişletilmiş Playwright assertions.
- **Düzeltme:** 10.6'da başlangıç ve çalışma zamanı `aria-expanded` ile `aria-controls` eşitlendi.

### ON-005 — Çevrimdışı geri dönüş bildirimi

- **Önem / Kategori:** Yüksek · PWA / Hata durumu
- **Konum:** `web/sw.js`, `#offlinebanner`.
- **Yeniden üretme:** Arşiv yüklendikten sonra ağ bağlantısını kes; ağ hatası durumunda Service Worker'ın cache yanıtı döndürmesini sağla.
- **Beklenen:** Son kayıtlı veri gösterildiğinde kullanıcı bunun cache kopyası olduğunu görmeli; bağlantı geri geldiğinde veri yeniden yüklenmeli.
- **Gözlenen:** Eski istemci yalnızca `navigator.onLine` kontrol ediyordu. Tarayıcı çevrimiçi görünse bile ağ isteği başarısız olduğunda cache kullanımı kullanıcıya açıkça bildirilmezdi.
- **Kanıt:** Eski `showOffline` fonksiyonu ve SW fallback'i.
- **Düzeltme:** 10.6 SW cache yanıtına `X-On-Numara-Offline: true` ekler; istemci bu işareti görünür bildirime dönüştürür ve `online` olayında tekrar yükleme dener.

### ON-006 — Tablo başlıkları

- **Önem / Kategori:** Orta · Erişilebilirlik
- **Konum:** 26 istatistik/sonuç tablosu.
- **Yeniden üretme:** DOM'daki her `table` öğesini caption ve başlık hücresi scope açısından tara.
- **Beklenen:** Tablo amacını anlatan caption, satır/sütun başlıkları için scope ve yatay kaydırılabilir mobil sarmalayıcılar bulunmalı.
- **Gözlenen:** İlk kaynak HTML'de 26 tablodan yalnızca 2'si caption içeriyordu; 125 `th` öğesinin tamamında scope vardı.
- **Kanıt:** Kaynak HTML sayımı; CI regression testi.
- **Düzeltme:** 10.6'da 24 açıklayıcı caption eklendi. Toplam 26/26 caption, 125/125 scope.

### ON-007 — Menüde eksik istatistik bağlantıları

- **Önem / Kategori:** Orta · Navigasyon
- **Konum:** Üst menü, #frekans, #istatistik.
- **Yeniden üretme:** Gelişmiş analizleri aç; menüden frekans ve dağılım/test içeriğine git.
- **Beklenen:** Sayfada önemli olan bu bölümlere menüden doğrudan gidilebilmeli; hash hedefi mevcut olmalı.
- **Gözlenen:** Menüde bu bölüm hedefleri yoktu.
- **Kanıt:** İlk HTML menü ve ilgili bölüm kimlikleri.
- **Düzeltme:** 10.6'da #frekans ve #istatistik menü öğeleri eklendi; hedef kimliklerinin DOM'da bulunduğu kontrol edildi.

### ON-008 — JavaScript kapalı durumu

- **Önem / Kategori:** Orta · Bozulmaya dayanıklılık
- **Konum:** Ana sayfa.
- **Yeniden üretme:** Tarayıcıda JavaScript'i devre dışı bırakıp sayfayı yenile.
- **Beklenen:** Uygulama gereksinimi açıklanmalı; temel arşiv/Excel dışa aktarma bağlantısı sağlanmalı.
- **Gözlenen:** İlk kaynakta `noscript` açıklaması yoktu.
- **Kanıt:** İlk ve güncel `index.html`.
- **Düzeltme:** 10.6'da `noscript` uyarısı ve JSON/Excel indirme bağlantıları eklendi.

### ON-009 — Monte Carlo nadir olaylarının yorumu

- **Önem / Kategori:** Orta · İstatistiksel dürüstlük
- **Konum:** Monte Carlo tablosu ve sonuç mesajı.
- **Yeniden üretme:** 100.000 deneme ile 10/10 kategorisini çalıştır; sıfır gözlem durumunu incele.
- **Beklenen:** Wilson aralığına girme/çıkma tek başına genel uygunluk testi olarak sunulmamalı; nadir olayın beklenen sayısı belirtilmeli.
- **Gözlenen:** Eski metin “teoriyle uyum” ifadesiyle aşırı yorumlanabilirdi.
- **Kanıt:** Eski ve yeni app sonuç metni; exact hypergeometric reference.
- **Düzeltme:** 10.6 metni bunun uygunluk testi olmadığını açıklar; 10/10 sıfır olduğunda beklenen olay sayısını gösterir.

### ON-010 — Adaptif yöntemde seçim yanlılığı

- **Önem / Kategori:** Orta · İstatistiksel dürüstlük
- **Konum:** Kendini güncelleyen yöntem, tahmin karnesi.
- **Yeniden üretme:** Son 30 çekilişte en yüksek toplamı yapan yöntemin seçildiği raporu oku.
- **Beklenen:** Geçmiş penceredeki en yüksek değerin gelecek üstünlüğü kanıtlamadığı açıklanmalı.
- **Gözlenen:** Eski “en iyi” dili sıcak el / kazanan yöntem algısını güçlendirebilirdi.
- **Kanıt:** `prediction_engine.py` adaptif pencere ve `web/app.js` rapor metni.
- **Düzeltme:** “En yüksek tekil isabet” dili ve seçim yanlılığı/ortalamaya dönüş uyarısı eklendi.

### ON-011 — 5–41 havuzu ve 44 alternatif pencere

- **Önem / Kategori:** Orta · Araştırma tasarımı
- **Konum:** 5–41 araştırma merkezi.
- **Yeniden üretme:** Alternatif havuz tablosundaki 44 komşu 37 sayılık aralığı incele.
- **Beklenen:** Keşifsel ve veri sonrası seçilmiş pencerelerin doğrulayıcı test olmadığı, çoklu test düzeltmesinin olmadığı ve 5–41'in kazanma olasılığını artırmadığı açık olmalı.
- **Gözlenen:** Eski açıklama yanlılık riskini kısaca söylüyordu ancak düzeltme/p-değeri durumunu söylemiyordu.
- **Kanıt:** `pool_research.py` 1–44 başlangıçlı alternatif havuz listesi; UI notu.
- **Düzeltme:** 10.6 metni post-hoc ve düzeltmesiz betimleyici karşılaştırma olduğunu açıklar. Sabit bir 10'lu kolon için havuz sınırı teorik çekiliş olasılığını artırmaz.

### ON-012 — Ön kayıt / hash zinciri iddiası

- **Önem / Kategori:** Orta · Kanıt bütünlüğü
- **Konum:** 10 kolon bölümü ve `data/predictions.json`.
- **Yeniden üretme:** Defterin hash zincirini doğrula; kayıt zamanını repo commit geçmişiyle karşılaştır.
- **Beklenen:** Kullanıcı zincir mekanizmasının neyi kanıtladığını ve neyi kanıtlamadığını anlamalı.
- **Gözlenen:** SHA-256 hash zinciri ve CI append-only denetimi mevcut; harici güvenilir zaman damgası veya bağımsız dijital imza yok.
- **Kanıt:** `prediction_engine.py` `record_id`, `verify_chain`, `check_append_only`; CI defter denetimi.
- **Düzeltme:** Arayüz iddiası hash zinciri + depo commit geçmişiyle sınırlandırıldı; harici imza olmadığı açıklandı.

### ON-013 — SEO/share meta bilgisi

- **Önem / Kategori:** Orta · SEO
- **Konum:** HTML head, hosting build.
- **Yeniden üretme:** Kaynak HTML head, /robots.txt, /sitemap.xml kontrol et.
- **Beklenen:** Canonical, og:url, twitter card, robots ve sitemap bulunmalı.
- **Gözlenen:** İlk statik kaynakta og:image, canonical, og:url, twitter card, robots meta, sitemap/robots dosyaları görünmüyordu.
- **Kanıt:** Eski `index.html` head ve builder output.
- **Düzeltme:** 10.6'da canonical, og:url, Twitter summary card ve robots meta; build aşamasında robots.txt ve sitemap.xml üretimi eklendi.
- **Doğrulama sınırı:** 10.6 deploy sonrası canlı dosyaların HTTP yanıtları doğrulanmalı.

### ON-014 — localStorage açıklaması

- **Önem / Kategori:** Orta · Gizlilik
- **Konum:** Sayfa footer.
- **Yeniden üretme:** Uygulamayı kullanıp DevTools Application/Storage > Local Storage içeriğini incele.
- **Beklenen:** Yerel kayıtların türü, nerede saklandığı ve silinme etkisi açıklanmalı.
- **Gözlenen:** Tema, görünüm, simülasyon geçmişi ve kolon kayıtları localStorage kullanıyor; ilk sayfa bu bilgiyi açıklamıyordu.
- **Kanıt:** `web/app.js` anahtarları `on-numara-theme`, `on-numara-adv`, `on-numara-mycols`, `on-numara-mc`.
- **Düzeltme:** Footer'da veri türü, tarayıcıda saklama ve temizlenince silinme açıklaması eklendi.

### ON-015 — Kaynak atfı ve sorumlu oyun yönlendirmesi

- **Önem / Kategori:** Orta · Etik / Lisans
- **Konum:** Footer ve CSV dışa aktarımları.
- **Beklenen:** Lotobak CC BY 4.0 atfı görülebilir olmalı; yardım kaynağı verilmelidir.
- **Gözlenen:** İlk footer'da atıf/yönlendirme yeterince görünür değildi.
- **Kanıt:** Lotobak veri sayfası ve YEDAM resmî destek bilgisi; güncel footer/CSV kodu.
- **Düzeltme:** Lotobak kaynak satırı, CC BY 4.0 linki ve YEDAM 115 erişimi eklendi. Dışa aktarımlarda kaynak atfı alanı var.
- **Not:** Kaynak atfı eklemek, Lotobil veya başka bir üçüncü tarafın kullanım şartlarını otomatik olarak onaylamaz; bu şartlar ayrıca incelenmelidir.

### ON-016 — Yerel uygulama / web sürümü kapsamı

- **Önem / Kategori:** Düşük · İçerik doğruluğu
- **Konum:** Açılış uyarısı.
- **Gözlenen:** Web sayfasındaki metin manuel CSV içe aktarma ve yedekleme özelliklerini yerel uygulamaya atfediyordu; web kullanıcıları için ölü uç gibi algılanabilirdi.
- **Düzeltme:** 10.6 açıklaması bu araçların yayımlanan web sürümünde bulunmadığını netleştirir.

### ON-017 — İlk HTML sürüm değeri

- **Önem / Kategori:** Düşük · Sürüm bilgisi
- **Gözlenen:** Statik ilk HTML içinde `v—` vardı; JS/veri yüklemeden önce sürüm boş görünüyordu.
- **Düzeltme:** HTML başlangıç sürümü 10.6.0 olarak ayarlandı.

### ON-018 — Lotobil kaynak erişimi

- **Önem / Kategori:** Doğrulanmalı · Kaynak güvenilirliği
- **Gözlenen:** CI kaynak kanıtı kontrolünde Lotobil sonuç URL'si 404 döndürdü; kaynak bağımsızlığı UNKNOWN ve politika doğrulanmadı olarak raporlandı; hiçbir kayıt doğrulanmışa terfi ettirilmedi.
- **Beklenen:** Kaynak URL ve kullanım koşulları erişilebilir olmalı; bozuk/şüpheli kaynaktan gelen veri doğrulanmış sayılmamalı.
- **Düzeltme/sonuç:** Otomatik doğrulama kapısı kayıtları doğrulanmamış bıraktı. Çalışan doğru yeni Lotobil URL'si bu oturumda doğrulanamadı.

## İstatistiksel doğrulama

On Numara kurallarına göre 80 sayıdan 10 seçilir, 22 sayı çekilir; Pazartesi ve Cuma çekilişi yapılır. İkramiye kategorileri 10, 9, 8, 7, 6 ve 0 isabettir.

Sabit bir 10 sayılık kolon için (X\sim Hypergeometric(N=80,K=22,n=10)):

- Beklenen isabet: (E[X]=10\times22/80=2.75).
- Tek sayının çekilme olasılığı: (22/80=0.275=\%27.5).
- İkramiye kategorilerinden birine girme olasılığı: (P(X\in\{0,6,7,8,9,10\})\approx0.0544527=\%5.4453).
- 10/10 olasılığı: (\approx3.9274\times10^{-7}\), yaklaşık 1 / 2,546,203.

Kodda hipergeometrik dağılım, exact kombinasyonlar, Wilson güven aralığı, Holm–Bonferroni, Beta sonsal hesapları, entropi ve kronolojik walk-forward denetimi mevcut; depo testleri özel fonksiyonları, teorik dağılımları, kombinasyon sonuçlarını ve gelecek veri sızıntısı engellerini kontrol ediyor. Bunlar kod/CI düzeyindeki testlerdir; eksik veya tek kaynaklı çekiliş arşivinin doğruluğunu ispatlamaz. Mevcut veride resmî doğrulanmış kayıt sayısı 0 olduğundan model eğitim kapısının kapalı tutulması gerekir.

## Hızlı kazanımlar

- [x] JSON/Excel indirme rotaları için Firebase rewrite ve MIME/disposition başlıkları.
- [x] Sayısal girişlerde katı doğrulama.
- [x] CSV'de UTF-8 BOM, noktalı virgül, CRLF, formül kaçışı ve kaynak atfı.
- [x] Çelişkili/boş sayı kayıtlarını arşiv CSV'sinde koruma.
- [x] Gelişmiş analiz düğmesi ARIA durumu.
- [x] 26 tablo için caption ve tüm th başlıklarında scope.
- [x] JS kapalı açıklaması ve temel dosya bağlantıları.
- [x] Monte Carlo / adaptif yöntem uyarıları.
- [x] YEDAM 115, Lotobak CC BY 4.0 atfı ve localStorage gizlilik açıklaması.
- [x] Canonical/share meta, robots.txt ve sitemap.xml üretimi.

## Yapısal / kalan işler

1. Arşiv doğrulama kaynakları için resmî sonuçla kanıtlanabilir eşleştirme ve kayıt başına kaynak kanıtı gerekir. Doğrulanmış veri olmadan AI eğitimi açılmamalı.
2. 44 alternatif havuz karşılaştırması keşifsel kalmalı. Eğer doğrulayıcı iddia üretilecekse önceden kayıtlı hipotez, bağımsız holdout dönemi ve çoklu test düzeltmesi gerekir.
3. Ön kayıt güveni için harici zaman damgası veya bağımsız imzalı kayıt servisi, hash zincirinden daha güçlü kanıt sağlar.
4. Canlıda Excel/CSV, cache-update/offline, service worker ilk kayıt/aktivasyon ve arşiv API indirme akışı gerçek cihazlarda doğrulanmalı.
5. Firefox, Edge, macOS/iOS Safari ve Android Chrome için ayrı tarayıcı test matrisine ihtiyaç var.
6. Lighthouse mobil/yavaş 4G, LCP/INP/CLS/TBT, bundle boyutları ve gerçek ağ/önbellek başlıkları ölçülmeli.
7. Kullanım koşulları, marka kullanımı ve Türkiye'deki şans oyunu tanıtım mevzuatı için hukuk incelemesi gerekir; bu teknik rapor hukuki görüş değildir.

## CI test kapsamı ve kalan doğrulama

- Mevcut otomatik paket: Python birim testleri, ledger append-only, hosting build, quality gate, Excel workbook verification, Playwright Chromium, axe-core ve ek responsive/JavaScript kapalı/offline senaryoları.
- Chromium testinde 360×780 ve 1280×900 ana akış; ek 320, 375, 768, 1024, 1440 ve yatay 844×390 yeniden akış kontrolleri eklendi.
- Axe taraması WCAG 2.0/2.1/2.2 A/AA etiketlerini kapsayacak şekilde güncellendi.
- Firefox/Edge/Safari/iOS gerçek cihaz taraması yapılmadı.
- Gerçek canlı HTTP status, Content-Type, CORS, Cache-Control, Content-Length ve dosya açılışı bu oturumda bağımsız olarak doğrulanamadı.
- Lighthouse/performance trace ve 4G throttling testi yapılmadı.
- iOS Safari indirme ve ana ekrana ekleme/kurulum istemi doğrulanmadı.

## Kaynaklar

- Resmî On Numara kuralları: https://www.millipiyangoonline.com/on-numara/kurallar
- Lotobak veri ve CC BY 4.0: https://www.lotobak.com.tr/veri/
- YEDAM telefon danışmanlığı: https://yedam.org.tr/telefon-ile-danismanlik
- GitHub PR: https://github.com/umitalgan061-sudo/on-numara/pull/26
