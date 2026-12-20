# On Numara 10.0 — Güvenlik

| Konu | Önlem |
|---|---|
| XSS | Tüm dış veriler `textContent` ile yazılır; kaynak bağlantıları yalnızca izinli alan adları ve https ile link olur. Hosting'de CSP: `script-src 'self'`, `worker-src 'self'`, `object-src 'none'`, `base-uri 'none'`, `frame-ancestors 'none'` (başlık) ve aynı politika meta etiketiyle. |
| Güvenli başlıklar | `X-Content-Type-Options`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `Permissions-Policy`, `Strict-Transport-Security`, `Cross-Origin-Opener-Policy`. |
| CSV enjeksiyonu | Tarayıcı CSV dışa aktarımında `= + - @` ve sekme/satır başıyla başlayan hücreler önek alır. Excel'de `strings_to_formulas=False`. |
| Yerel API | Yalnızca 127.0.0.1; her oturumda yeni rastgele anahtar (`X-Local-Token`); Host ve Origin denetimi (DNS rebinding ve siteler arası istek engeli, CSRF karşılığı); ağır uçlarda hız sınırı; 20 MB gövde sınırı; senkronizasyon saatte bir. |
| Dosya yükleme | CSV içe aktarma 20 MB sınırı, başlık doğrulaması, satır bazında doğrulama. |
| Uzun işlemler | Tarayıcıda Web Worker, ilerleme ve iptal; deneme üst sınırı 50 milyon. |
| Gizli anahtarlar | Depoda anahtar yok; Firebase servis hesabı yalnızca GitHub secret. |
| Yedekleme | Yerel SQLite `backup` API'siyle tutarlı kopya. |
| Altyapı | Ücretsiz plan; başka Firebase sitelerine dokunulmaz, hedef eşlemesi iş akışında doğrulanır. |

Değerlendirilip uygulanmayanlar: kimlik doğrulama (statik site yalnızca okunur, yerel API dışarıya açık değil).
