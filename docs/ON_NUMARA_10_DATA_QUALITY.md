# On Numara 10.0 — Veri kalitesi

## Durumlar
OFFICIAL_VERIFIED, CROSS_VERIFIED, SINGLE_SOURCE, PENDING_VERIFICATION, CONFLICTED. Doğrulama altyapısı tamamlanana kadar hiçbir kayıt otomatik olarak ilk ikisine yükseltilmez. Çelişkili kayıtların sayıları gösterilmez ve analize alınmaz.

## Kaynak bağımsızlığı
Lotobak açık CSV'si 2020 sonrası için Sisal Şans yayınından, 2002–2012 arşivi MPİ verisinden türetilmiştir. Lotobil, Sonucu.gen.tr gibi siteler aynı köke dayanıyor olabilir; aynı kökten beslenen iki site bağımsız doğrulama sayılmaz.

## 20 Aralık 2026 kurtarması
- Kaynak: Lotobak MPİ türevi aylık arşiv sayfaları, robots.txt'ye uyularak (en az 2 sn aralık).
- İş akışı: Historical recovery audit, koşu 50630275495, yalnızca inceleme amaçlı çıktı.
- Kontroller: 517 benzersiz Pazartesi tarihi; her kayıtta 1–80 arası 22 farklı sayı; çekiliş numaraları 22–538 kesintisiz ve 2002'nin 1–21'inin devamı; haftalık aralık; mevcut kayıtlarla çakışma yok; aynı sayı kümesi iki kez yok.
- Durum: SINGLE_SOURCE (resmî doğrulama değil).

## Yıllara göre kapsam
| Dönem | Kayıt | Not |
|---|---|---|
| 2002 (Ağu–Ara) | 21 | Lotobak/MPİ türevi |
| 2003–2011 | yılda 52–53 | Lotobak/MPİ türevi |
| 2012 (Oca–Kas) | 48 | Aralık 2012 kaynakta yok |
| Ara 2012–Tem 2020 | 0 | Kaynak bulunamadı |
| Ağu 2020–bugün | açık CSV | Pazartesi/Cuma; tek kaynak |

Güncel yıl için nominal takvime göre eksik tarihler `state.quality` ve Excel'deki `Eksik_Veriler` sayfasında listelenir. Eksik veri üretilmez, uydurulmaz; mevcut arşiv otomatik silinmez (`release_guard`).
