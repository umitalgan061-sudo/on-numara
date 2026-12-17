# On Numara — Araştırma Laboratuvarı v0.1.0

Yerel Python uygulaması. Bahis işlemi yok, kazanma avantajı iddiası yok. 13 çekiliş, 26 gözlem, 12 teyit bekleyen, 1 çelişkili; kesin doğrulanan 0. Veri arşivi eksik. Derin öğrenme, kaynak keşfi, sürekli otomasyon henüz yok.

Windows: BASLAT.bat. Alternatif: Python 3.10+, pip install -r requirements.txt; python app.py. Yerel adres http://127.0.0.1:8788/. Veri data/on_numara.sqlite3 içinde. Excel ekrandan indirilir. Tek seferlik senkronizasyon: python app.py --sync. Test: python -m unittest discover -s tests -v.

Kaynaklar: Lotobak (CC BY 4.0) https://www.lotobak.com.tr/veri/ ; Lotobil https://www.lotobil.com/On-Numara-Butun-Sonuc-Listesi ; resmi kurallar https://www.millipiyangoonline.com/on-numara/kurallar . Kaynak eşleşmesi bağımsız doğrulama değildir. Yalnızca resmi/bağımsız doğrulanan kayıtlar eğitimde kullanılır. 

Firebase Hosting: python scripts/build_hosting.py komutu salt okunur public/ klasörünü ve Excel dosyasını oluşturur. Python motoru ve otomasyonlar Hosting üzerinde çalışmaz. Yalnızca On Numara'ya ayrılmış Firebase projesi/site kullanılmalıdır; başka siteleri değiştirmeyin. Firebase CLI ile firebase login, firebase projects:list, firebase deploy --only hosting --project PROJE_KIMLIGI. Ücretli hizmet gerekmez. GitHub Actions testi ve hosting derlemesini çalıştırır; canlı dağıtım kimliği ve erişimi ayrıca yapılandırılmalıdır.
