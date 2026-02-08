# Google Calendar API Kurulum Rehberi - Hızlı Adımlar

## 🎯 1. Google Cloud Console'a Giriş

1. **https://console.cloud.google.com/** adresine gidin
2. Google hesabınızla giriş yapın (eğitim için kullanacağınız hesap)

---

## 📌 2. Yeni Proje Oluşturma

1. Üst menüden **"Proje Seç"** (Select a project) tıklayın
2. **"YENİ PROJE"** (NEW PROJECT) butonuna tıklayın
3. Proje adı: **"Online Eğitim Projesi"** (veya istediğiniz isim)
4. **"Oluştur"** (Create) butonuna tıklayın
5. Proje oluşturulduktan sonra üst menüden yeni projeyi seçin

---

## 🔧 3. Google Calendar API'yi Etkinleştirme

1. Sol menüden **"API'ler ve Hizmetler"** (APIs & Services) > **"Kütüphane"** (Library)
2. Arama kutusuna **"Google Calendar API"** yazın
3. **"Google Calendar API"** seçeneğine tıklayın (⚠️ "CalDAV API" değil!)
4. **"ETKİNLEŞTİR"** (ENABLE) butonuna tıklayın
5. Yeşil onay mesajı görünecek

---

## 🔐 4. OAuth Onay Ekranı (Consent Screen) Yapılandırma

### 4.1. OAuth Consent Screen'e Git
- Sol menüden **"APIs & Services"** > **"OAuth consent screen"**
- Eğer "Google Auth Platform not configured yet" görüyorsanız, **"Get started"** tıklayın

### 4.2. Uygulama Bilgileri
- **Uygulama adı**: "Online Eğitim Sistemi"
- **Kullanıcı destek e-postası**: E-posta adresinizi seçin
- **"Sonraki"** (Next) tıklayın

### 4.3. Kitle (Audience) - User Type
- **"Harici"** (External) seçin
- **"Sonraki"** (Next) tıklayın

### 4.4. İletişim Bilgileri
- Geliştirici e-posta adresinizi girin
- **"Sonraki"** (Next) tıklayın

### 4.5. İzinler (Scopes) Ekleme
- **"İzinleri düzenle"** (Edit app permissions) veya **"ADD OR REMOVE SCOPES"** tıklayın
- Arama kutusuna **"calendar"** yazın
- **"https://www.googleapis.com/auth/calendar"** seçin (kutuyu işaretleyin)
- **"Güncelle"** (Update) tıklayın
- **"Kaydet ve devam et"** (Save and continue) tıklayın

### 4.6. Test Kullanıcıları Ekleme
- **"Kullanıcı ekle"** (Add users) tıklayın
- Dersleri oluşturacak öğretmenin Google e-posta adresini girin
- **"Ekle"** (Add) tıklayın
- **"Kaydet ve devam et"** (Save and continue) tıklayın

### 4.7. Özet
- Özet sayfasını kontrol edin
- **"Gösterge paneline dön"** (Back to dashboard) tıklayın

---

## 🔑 5. OAuth 2.0 Kimlik Bilgileri (Credentials) Oluşturma

**⚠️ EN ÖNEMLİ ADIM - Burada `credentials.json` dosyasını alacaksınız!**

1. Sol menüden **"APIs & Services"** > **"Kimlik bilgileri"** (Credentials)
2. Üstte **"+ KİMLİK BİLGİSİ OLUŞTUR"** (+ CREATE CREDENTIALS) tıklayın
3. **"OAuth istemci kimliği"** (OAuth client ID) seçin
4. **Uygulama türü**: **"Web uygulaması"** (Web application) seçin
5. **Ad**: "Online Eğitim Web Client" (veya istediğiniz isim)
6. **Yetkili JavaScript kaynakları** (Authorized JavaScript origins):
   - **"+ URI EKLE"** (+ ADD URI) tıklayın
   - `http://localhost:8000` yazın ve Enter
7. **Yetkili yönlendirme URI'leri** (Authorized redirect URIs):
   - **"+ URI EKLE"** (+ ADD URI) tıklayın
   - `http://localhost:8000/oauth2callback/` yazın ve Enter
   - ⚠️ **ÖNEMLİ**: Sonunda `/` (slash) olmalı!
8. **"OLUŞTUR"** (CREATE) tıklayın
9. Popup pencerede:
   - **İstemci kimliği** (Client ID) görünecek
   - **İstemci gizli anahtarı** (Client Secret) görünecek
10. **"JSON İNDİR"** (DOWNLOAD JSON) butonuna tıklayın
    - Dosya bilgisayarınıza inecek (genellikle İndirilenler klasörüne)
11. İndirilen dosyayı bulun ve **`credentials.json`** olarak yeniden adlandırın
12. Bu dosyayı projenizin **kök dizinine** taşıyın
    - Yani `manage.py` dosyasının yanına koyun
    - Dosya yolu: `C:\Users\sevin\Desktop\online-egitim-projesi\credentials.json`

---

## 📦 6. Python Paketlerini Yükleme

PowerShell veya CMD'de:

```powershell
# Proje klasörüne gidin
cd C:\Users\sevin\Desktop\online-egitim-projesi

# Virtual environment aktifleştirin (eğer kullanıyorsanız)
.\venv\Scripts\activate

# Paketleri yükleyin
pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib
```

---

## 🚀 7. İlk Kullanım ve OAuth Onayı

1. Django sunucunuzu başlatın:
   ```bash
   python manage.py runserver
   ```

2. Bir ders oluşturun veya mevcut bir dersi başlatın

3. İlk kez Google Meet toplantısı oluşturulmaya çalışıldığında:
   - Tarayıcıda otomatik olarak bir Google giriş sayfası açılacak
   - **ADIM 4.6'da eklediğiniz test kullanıcısının** Google hesabıyla giriş yapın
   - "Bu uygulama güvenli değil" uyarısı görürseniz:
     - **"Gelişmiş"** (Advanced) tıklayın
     - **"Güvenli olmayan siteye git"** (Go to unsafe site) seçeneğine tıklayın
   - İzinleri onaylayın (Calendar erişimi isteyecek)
   - Onaylandıktan sonra `token.pickle` dosyası proje kök dizininde otomatik oluşturulacak
   - Bu dosya bir daha sormayacak (token geçerli olduğu sürece)

---

## 🔄 Alternatif: Otomatik Bağlantı (Service Account) – OAuth Gerekmez

**"Google'a Bağlan" butonuna hiç basmadan** Meet linklerinin otomatik oluşmasını istiyorsanız Service Account kullanın. Tek seferlik kurulum yeterlidir.

### Adımlar

1. **Google Cloud Console** > aynı proje > **APIs & Services** > **Credentials**
2. **+ CREATE CREDENTIALS** > **Service account**
3. Service account adı verin, **Create and Continue** > **Done**
4. Oluşan service account satırına tıklayın > **Keys** sekmesi > **Add Key** > **Create new key** > **JSON** > İndir
5. İndirilen JSON dosyasını metin editörüyle açın, **içeriğin tamamını** kopyalayın
6. **Yönetim Paneli** > **Site Ayarları** > **Google Meet** bölümü:
   - **Otomatik bağlantı (Service Account)** kutusunu işaretleyin
   - **Service Account JSON** alanına kopyaladığınız JSON’u yapıştırın
   - **Takvim ID / E-posta**: Meet etkinliklerinin oluşturulacağı takvimin e-posta adresini girin (örn. `dersler@okul.edu` veya `primary`). Bu takvimin, Service Account e-postasına (**Keys** sayfasında veya JSON içindeki `client_email`) **paylaşılmış** olması gerekir:
     - Google Calendar’da ilgili takvime gidin > **Ayarlar ve paylaşım** > **Belirli kişilerle paylaş** > Service Account e-postasını ekleyin (**Etkinlikleri değiştirme** yetkisi verin)
7. **Kaydet**

Bundan sonra ders başlatıldığında Meet linki **otomatik** oluşur; admin onayı veya "Google'a Bağlan" gerekmez.

---

## ✅ 8. Test ve Doğrulama

1. Bir ders oluşturun veya mevcut bir dersi başlatın
2. Sistem Google Calendar API kullanarak gerçek bir Google Meet toplantısı oluşturacak
3. Toplantı linki otomatik olarak kaydedilecek
4. Linki kopyalayıp tarayıcıda açarak test edin - gerçek bir Google Meet toplantısı açılmalı

---

## 📁 Dosya Yapısı

Kurulum sonrası proje kök dizininizde şu dosyalar olmalı:

```
online-egitim-projesi/
├── manage.py
├── credentials.json          ← Google Cloud Console'dan indirdiğiniz dosya
├── token.pickle             ← İlk OAuth onayından sonra otomatik oluşur
└── ...
```

---

## ⚠️ Önemli Notlar

1. **`credentials.json` dosyasını GİT'e eklemeyin!**
   - `.gitignore` dosyanıza ekleyin: `credentials.json` ve `token.pickle`

2. **Production ortamı için:**
   - OAuth consent screen'i **"PUBLISH APP"** yaparak yayınlayın
   - Production domain'inizi **Authorized redirect URIs**'e ekleyin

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

### ❌ "Access blocked: This app's request is invalid"
- **Sebep**: OAuth onay ekranı yapılandırması eksik veya test kullanıcısı eklenmemiş
- **Çözüm**: 
  - ADIM 4.6'yı kontrol edin - Test kullanıcısı eklendi mi?
  - ADIM 4.5'i kontrol edin - Calendar scope eklendi mi?
  - Giriş yaptığınız Google hesabı, test kullanıcıları listesinde olmalı

### ❌ "Redirect URI mismatch"
- **Sebep**: Authorized redirect URI yanlış yapılandırılmış
- **Çözüm**: 
  - ADIM 5, adım 7'yi kontrol edin
  - Redirect URI tam olarak şöyle olmalı: `http://localhost:8000/oauth2callback/`
  - Sonunda `/` (slash) olmalı!
  - Büyük/küçük harf duyarlı - tam olarak aynı olmalı

---

## 📚 Ek Kaynaklar

- [Google Calendar API Dokümantasyonu](https://developers.google.com/calendar/api)
- [Google OAuth 2.0 Rehberi](https://developers.google.com/identity/protocols/oauth2)
- [Google Cloud Console](https://console.cloud.google.com/)

---

## 💡 Hızlı Kontrol Listesi

- [ ] Google Cloud Console'da proje oluşturuldu
- [ ] Google Calendar API etkinleştirildi
- [ ] OAuth consent screen yapılandırıldı (Harici/External seçildi)
- [ ] Calendar scope eklendi
- [ ] Test kullanıcısı eklendi
- [ ] OAuth credentials oluşturuldu (Web application)
- [ ] `credentials.json` dosyası indirildi ve proje kök dizinine taşındı
- [ ] Python paketleri yüklendi
- [ ] İlk OAuth onayı yapıldı ve `token.pickle` oluşturuldu
- [ ] Test edildi - gerçek Google Meet linki oluşturuldu












