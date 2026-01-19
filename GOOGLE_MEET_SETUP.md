# Google Meet API Kurulum Rehberi

## 🎯 API Almak İçin Gitmeniz Gereken Yer

**Google Cloud Console**: https://console.cloud.google.com/

---

## 📌 Hızlı Başlangıç (Özet)

1. **Google Cloud Console'a gidin**: https://console.cloud.google.com/
2. **Yeni proje oluşturun**
3. **Google Calendar API'yi etkinleştirin**
4. **OAuth onay ekranını yapılandırın** (User Type: Harici/External seçin)
5. **OAuth kimlik bilgileri oluşturun** ve `credentials.json` dosyasını indirin
6. **Dosyayı proje kök dizinine koyun** (`manage.py` ile aynı yere)
7. **Python paketlerini yükleyin**
8. **Test edin!**

**Detaylı adımlar aşağıda açıklanmıştır.**

---

## 💰 API Ücretlendirmesi

### ✅ ÜCRETSİZ KOTA

**Google Calendar API tamamen ücretsizdir** ve cömert bir ücretsiz kota sunar:

- **Günlük ücretsiz kota**: 1,000,000 (1 milyon) istek/gün
- **Saniye başına limit**: 100 istek/saniye
- **Aylık limit**: ~30 milyon istek/ay

### 📊 Sizin Durumunuz

Online eğitim projeniz için:
- Her ders başlatıldığında **1 API isteği** yapılır (Google Meet toplantısı oluşturma)
- Günde 100 ders başlatılsa bile → **100 istek/gün** (ücretsiz kotanın %0.01'i)
- Ayda 3,000 ders başlatılsa bile → **3,000 istek/ay** (ücretsiz kotanın %0.01'i)

**Sonuç**: Normal kullanım için **tamamen ücretsizdir** ve ek ücret ödemeniz gerekmez! 🎉

### ⚠️ Ücretli Kullanım (Çok Nadir)

Sadece aşağıdaki durumlarda ücret ödenir:
- Günde **1 milyondan fazla** istek yaparsanız
- Saniyede **100'den fazla** istek yaparsanız

Bu durumlar normal bir eğitim platformu için **neredeyse imkansızdır**.

### 📝 Özet

- ✅ **API kullanımı ücretsizdir**
- ✅ **Kredi kartı bilgisi gerekmez** (ücretsiz kullanım için)
- ✅ **Normal kullanımda hiçbir ücret ödemezsiniz**
- ⚠️ Sadece çok yüksek hacimli kullanımda (1M+ istek/gün) ücretlendirme başlar

---

## 📋 Önemli Not

Şu anda sistem deterministik (her ders için aynı) Google Meet kodları oluşturmaktadır. Bu kodlar **gerçek Google Meet toplantıları değildir**. Kullanıcılar bu linklere tıkladığında Google Meet'te "Toplantı bulunamadı" hatası alabilir.

Gerçek Google Meet toplantıları oluşturmak için **Google Calendar API** entegrasyonu gereklidir. Bu entegrasyon OAuth 2.0 gerektirir.

---

## 🚀 Adım Adım Kurulum

### ADIM 1: Google Cloud Console'a Giriş Yapın

1. Tarayıcınızda **https://console.cloud.google.com/** adresine gidin
2. Google hesabınızla giriş yapın (eğitim için kullanacağınız Google hesabı)
   - Eğer birden fazla Google hesabınız varsa, doğru hesabı seçtiğinizden emin olun

### ADIM 2: Yeni Proje Oluşturun

1. Üst menüden **"Proje Seç"** (Select a project) yazısına tıklayın
2. Açılan pencerede **"YENİ PROJE"** (NEW PROJECT) butonuna tıklayın
3. **Proje adı** (Project name) alanına: **"Online Eğitim Projesi"** yazın (veya istediğiniz isim)
4. **"Oluştur"** (Create) butonuna tıklayın
5. Proje oluşturulduktan sonra (birkaç saniye sürebilir), üst menüden yeni oluşturduğunuz projeyi seçin
   - Proje adı üst menüde görünecek

### ADIM 3: Google Calendar API'yi Etkinleştirin

1. Sol menüden **"API'ler ve Hizmetler"** (APIs & Services) > **"Kütüphane"** (Library) seçin
2. Üstteki arama kutusuna **"Google Calendar API"** yazın
3. Arama sonuçlarından **"Google Calendar API"** seçeneğine tıklayın
   - ⚠️ **DİKKAT**: "CalDAV API" değil, **"Google Calendar API"** seçin!
4. Açılan sayfada **"ETKİNLEŞTİR"** (ENABLE) butonuna tıklayın
5. API etkinleştirildiğinde yeşil bir onay mesajı göreceksiniz
   - "API enabled" (API etkinleştirildi) mesajı görünecek

### ADIM 4: OAuth 2.0 Onay Ekranı (Consent Screen) Yapılandırın

**Yeni Arayüz İçin Adımlar:**

1. Sol menüden **"APIs & Services"** > **"OAuth consent screen"** seçin
2. Eğer "Google Auth Platform not configured yet" mesajı görüyorsanız, **"Get started"** butonuna tıklayın

**ADIM 4.1: Uygulama Bilgileri (Application Information)**

1. **Uygulama adı** (Application name) alanına: **"Online Eğitim Sistemi"** yazın (veya istediğiniz isim)
2. **Kullanıcı destek e-postası** (User support email) dropdown'ından e-posta adresinizi seçin
3. **"Sonraki"** (Next) butonuna tıklayın

**ADIM 4.2: Kitle (Audience) - User Type Seçimi**

1. **Kitle türü** (User Type) seçimi:
   - **"Harici"** (External) seçin → Kişisel Google hesabı için
   - **"Dahili"** (Internal) → Sadece Google Workspace kuruluşları için (genellikle bu seçilmez)
2. **"Sonraki"** (Next) butonuna tıklayın

**ADIM 4.3: İletişim Bilgileri (Contact Information)**

1. **Geliştirici iletişim bilgileri** (Developer contact information) bölümünde:
   - E-posta adresinizi girin
2. **"Sonraki"** (Next) butonuna tıklayın

**ADIM 4.4: İzinler (Scopes) Ekleme**

1. **"İzinleri düzenle"** (Edit app permissions) veya **"ADD OR REMOVE SCOPES"** butonuna tıklayın
2. Arama kutusuna **"calendar"** yazın
3. **"https://www.googleapis.com/auth/calendar"** iznini seçin (yanındaki kutuyu işaretleyin)
4. **"Güncelle"** (Update) veya **"UPDATE"** butonuna tıklayın
5. **"Kaydet ve devam et"** (Save and continue) butonuna tıklayın

**ADIM 4.5: Test Kullanıcıları Ekleme**

1. **"Test kullanıcıları"** (Test users) bölümünde:
   - **"Kullanıcı ekle"** (Add users) butonuna tıklayın
   - Dersleri oluşturacak öğretmenin Google e-posta adresini girin
   - **"Ekle"** (Add) butonuna tıklayın
2. **"Kaydet ve devam et"** (Save and continue) butonuna tıklayın

**ADIM 4.6: Özet ve Tamamlama**

1. Özet sayfasını kontrol edin
2. **"Gösterge paneline dön"** (Back to dashboard) veya **"Tamamla"** (Finish) butonuna tıklayın

### ADIM 5: OAuth 2.0 Kimlik Bilgileri (Credentials) Oluşturun

**Bu adım en önemli adımdır! Burada `credentials.json` dosyasını alacaksınız.**

1. Sol menüden **"APIs & Services"** > **"Kimlik bilgileri"** (Credentials) seçin
2. Üstte **"+ KİMLİK BİLGİSİ OLUŞTUR"** (+ CREATE CREDENTIALS) butonuna tıklayın
3. Açılan menüden **"OAuth istemci kimliği"** (OAuth client ID) seçin
4. **Uygulama türü** (Application type) dropdown'ından **"Web uygulaması"** (Web application) seçin
5. **Ad** (Name) alanına: **"Online Eğitim Web Client"** yazın (veya istediğiniz isim)
6. **Yetkili JavaScript kaynakları** (Authorized JavaScript origins) bölümünde:
   - **"+ URI EKLE"** (+ ADD URI) butonuna tıklayın
   - `http://localhost:8000` yazın ve Enter'a basın
7. **Yetkili yönlendirme URI'leri** (Authorized redirect URIs) bölümünde:
   - **"+ URI EKLE"** (+ ADD URI) butonuna tıklayın
   - `http://localhost:8000/oauth2callback/` yazın ve Enter'a basın
   - ⚠️ **ÖNEMLİ**: Sonunda `/` (slash) olmalı!
   - (Production için domain'inizi de ekleyin, örn: `https://yourdomain.com/oauth2callback/`)
8. **"OLUŞTUR"** (CREATE) butonuna tıklayın
9. Bir popup penceresi açılacak ve şu bilgileri gösterecek:
   - **İstemci kimliği** (Client ID): Uzun bir metin
   - **İstemci gizli anahtarı** (Client Secret): Uzun bir metin
10. **"JSON İNDİR"** (DOWNLOAD JSON) butonuna tıklayın
    - Dosya bilgisayarınıza inecek (genellikle İndirilenler klasörüne)
11. İndirilen dosyayı bulun ve **`credentials.json`** olarak yeniden adlandırın
12. Bu dosyayı projenizin **kök dizinine** taşıyın
    - Yani `manage.py` dosyasının yanına koyun
    - Dosya yolu şöyle olmalı: `C:\Users\sevin\Desktop\online-egitim-projesi\credentials.json`

### ADIM 6: Gerekli Python Paketlerini Yükleyin

**Windows PowerShell veya CMD kullanarak:**

1. Proje klasörünüze gidin: `C:\Users\sevin\Desktop\online-egitim-projesi`
2. Terminal/komut satırını açın (PowerShell veya CMD)
3. Virtual environment'ı aktifleştirin (eğer kullanıyorsanız):

```powershell
# PowerShell için
.\venv\Scripts\activate

# CMD için
venv\Scripts\activate
```

4. Şu komutu çalıştırın:

```bash
pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib
```

5. Paketler yüklendikten sonra başarı mesajı göreceksiniz

### ADIM 7: İlk Kullanım ve OAuth Onayı

1. Django sunucunuzu başlatın:
   ```bash
   python manage.py runserver
   ```

2. Tarayıcınızda admin paneline gidin veya sistem üzerinden bir ders oluşturun/başlatın

3. İlk kez Google Meet toplantısı oluşturulmaya çalışıldığında:
   - Tarayıcıda otomatik olarak bir Google giriş sayfası açılacak
   - **ADIM 4.5'te eklediğiniz test kullanıcısının** Google hesabıyla giriş yapın
   - "Bu uygulama güvenli değil" uyarısı görürseniz, **"Gelişmiş"** (Advanced) > **"Güvenli olmayan siteye git"** (Go to unsafe site) seçeneğine tıklayın
   - İzinleri onaylayın (Calendar erişimi isteyecek)
   - Onaylandıktan sonra `token.pickle` dosyası proje kök dizininde otomatik oluşturulacak
   - Bu dosya bir daha sormayacak (token geçerli olduğu sürece)

### ADIM 8: Test ve Doğrulama

1. Bir ders oluşturun veya mevcut bir dersi başlatın
2. Sistem Google Calendar API kullanarak gerçek bir Google Meet toplantısı oluşturacak
3. Toplantı linki otomatik olarak kaydedilecek ve kullanılabilir olacak
4. Linki kopyalayıp tarayıcıda açarak test edin - gerçek bir Google Meet toplantısı açılmalı

---

## 📁 Dosya Yapısı

Kurulum sonrası proje kök dizininizde şu dosyalar olmalı:

```
online-egitim-projesi/
├── manage.py
├── credentials.json          ← Google Cloud Console'dan indirdiğiniz dosya
├── token.pickle             ← İlk OAuth onayından sonra otomatik oluşur
├── courses/
│   ├── google_calendar_api.py
│   └── google_meet_helper.py
└── ...
```

---

## ⚠️ Önemli Güvenlik Notları

1. **`credentials.json` dosyasını GİT'e eklemeyin!**
   - `.gitignore` dosyanıza ekleyin: `credentials.json` ve `token.pickle`
   
2. **Production ortamı için:**
   - OAuth consent screen'i **"PUBLISH APP"** yaparak yayınlayın
   - Production domain'inizi **Authorized redirect URIs**'e ekleyin
   - Environment variables kullanarak credentials'ları saklayın

---

## 🔧 Sorun Giderme

### ❌ "Toplantı bulunamadı" hatası
- **Sebep**: Google Calendar API kurulumu yapılmamış veya `credentials.json` dosyası eksik
- **Çözüm**: 
  - ADIM 3'ü kontrol edin - API etkinleştirildi mi?
  - ADIM 5'i kontrol edin - `credentials.json` dosyası `manage.py` ile aynı dizinde mi?

### ❌ OAuth hatası / "credentials.json bulunamadı"
- **Sebep**: `credentials.json` dosyası eksik veya yanlış konumda
- **Çözüm**: 
  - Dosyanın tam yolu: `C:\Users\sevin\Desktop\online-egitim-projesi\credentials.json` olmalı
  - `manage.py` dosyası ile aynı klasörde olduğundan emin olun
  - Dosya adının tam olarak `credentials.json` olduğundan emin olun (`.txt` uzantısı olmamalı)

### ❌ Token hatası / "Token geçersiz" / "Token expired"
- **Sebep**: Token süresi dolmuş veya geçersiz
- **Çözüm**: 
  - `token.pickle` dosyasını silin (proje kök dizininden)
  - Django sunucusunu yeniden başlatın
  - Bir ders başlattığınızda tekrar OAuth onayı isteyecek

### ❌ "Access blocked: This app's request is invalid" / "Erişim engellendi"
- **Sebep**: OAuth onay ekranı yapılandırması eksik veya test kullanıcısı eklenmemiş
- **Çözüm**: 
  - ADIM 4.5'i kontrol edin - Test kullanıcısı eklendi mi?
  - ADIM 4.4'ü kontrol edin - Calendar scope eklendi mi?
  - Giriş yaptığınız Google hesabı, test kullanıcıları listesinde olmalı

### ❌ "Redirect URI mismatch" / "Yönlendirme URI uyuşmazlığı"
- **Sebep**: Authorized redirect URI yanlış yapılandırılmış
- **Çözüm**: 
  - ADIM 5, adım 7'yi kontrol edin
  - Redirect URI tam olarak şöyle olmalı: `http://localhost:8000/oauth2callback/`
  - Sonunda `/` (slash) olmalı!
  - Büyük/küçük harf duyarlı - tam olarak aynı olmalı

### ❌ "User Type" seçeneği görünmüyor
- **Sebep**: Yeni arayüzde farklı bir yerde
- **Çözüm**: 
  - ADIM 4.1'i tamamlayın (Uygulama Bilgileri formunu doldurun)
  - "Sonraki" butonuna tıklayın
  - ADIM 4.2'de (Kitle/Audience) User Type seçeneğini göreceksiniz

### ❌ Python paketleri yüklenmiyor
- **Sebep**: Virtual environment aktif değil veya pip güncel değil
- **Çözüm**: 
  - Virtual environment'ı aktifleştirin: `.\venv\Scripts\activate`
  - Pip'i güncelleyin: `python -m pip install --upgrade pip`
  - Tekrar deneyin: `pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib`

---

## 📚 Ek Kaynaklar

- [Google Calendar API Dokümantasyonu](https://developers.google.com/calendar/api)
- [Google OAuth 2.0 Rehberi](https://developers.google.com/identity/protocols/oauth2)
- [Google Cloud Console](https://console.cloud.google.com/)

---

## 🔄 Şimdilik Kullanılan Çözüm

API kurulumu yapılmadıysa, sistem her ders için deterministik bir kod oluşturur. Bu kodlar:
- Her ders için aynıdır (deterministic)
- Akademisyen ve öğrenciler aynı linki kullanır
- Ancak gerçek toplantılar değildir
- Kullanıcılar Google Meet'te manuel olarak toplantı oluşturmalıdır


