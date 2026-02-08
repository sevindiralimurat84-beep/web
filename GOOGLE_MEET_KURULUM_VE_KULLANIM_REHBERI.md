# Google Meet Kurulum ve Kullanım Rehberi

Bu dosya, projede Google Meet toplantı linklerinin nasıl oluşturulduğunu, admin tarafında **tek seferlik** ne yapılması gerektiğini ve günlük kullanımda **tekrar bağlanma** gerekip gerekmediğini adım adım anlatır.

---

## 1. Genel Mantık

- Öğretmen panelden **“Ders Başlat”** dediğinde sistem, Google Calendar API ile bir Meet toplantısı oluşturur ve linki derse yazar.
- Bunun için iki yöntem vardır:
  - **OAuth:** Bir kez admin’den “Google'a Bağlan” ile yetkilendirme; sonrasında **tekrar tekrar bağlanmaya gerek yok**.
  - **Service Account:** JSON’u Site Ayarları’na yapıştırırsınız; **hiç “Google'a Bağlan” kullanılmaz**.

---

## 2. OAuth Yöntemi (Bu Projede Kullanılan)

### 2.1 Ne Yapıldı?

1. **credentials.json**  
   Google Cloud Console’dan indirilen OAuth client JSON, proje köküne `credentials.json` olarak kondu (veya `client_secret_*.json` ismiyle bırakıldı; sistem otomatik bulur).

2. **Tek seferlik “Google'a Bağlan”**  
   Admin (veya yetkili biri) bir kez tarayıcıda “Google'a Bağlan” sayfasına gidip Google hesabıyla giriş yaptı ve izin verdi.

3. **token.pickle**  
   Bu işlemden sonra proje kökünde `token.pickle` dosyası oluştu. Uygulama artık bu token ile Meet linki oluşturur; süresi dolunca `refresh_token` ile yeniler.

### 2.2 Admin’den Tekrar Tekrar Bağlanmam Gerekir mi?

**Hayır.** Bir kez “Google'a Bağlan” yaptıysanız:

- Normal kullanımda **tekrar admin’den bağlanmanız gerekmez**.
- Token `token.pickle` içinde saklanır; süre dolunca uygulama kendisi yeniler.
- Her “Ders Başlat” işleminde bu token kullanılır.

**Tekrar “Google'a Bağlan” gerekir mi?**

Sadece şu durumlarda:

- `token.pickle` dosyası silinir veya taşınırsa,
- Google hesabında “Erişim verilen uygulamalar”dan bu uygulamanın erişimi kaldırılırsa,
- Sunucu / bilgisayar değişir ve `token.pickle` kopyalanmazsa.

---

## 3. Sıfırdan Kurulum (Yeni Sunucu veya Yeni Kurulum)

### Adım 1: Google Cloud Console

1. **https://console.cloud.google.com/** adresine gidin, proje seçin (veya yeni proje oluşturun).
2. **APIs & Services** → **Library** → “Google Calendar API” arayın → **Enable**.
3. **APIs & Services** → **OAuth consent screen**  
   - Uygulama türü: **External**  
   - Scopes: `https://www.googleapis.com/auth/calendar` ekleyin.  
   - Test kullanıcısı olarak Meet’i kullanacak Google e-postasını ekleyin (Test modundaysa).

### Adım 2: OAuth Client JSON Alma

1. **APIs & Services** → **Credentials** → **+ CREATE CREDENTIALS** → **OAuth client ID**.
2. Uygulama türü: **Web application**.
3. **Authorized redirect URIs** kısmına ekleyin (sonundaki `/` önemli):  
   - Yerel: `http://localhost:8000/oauth2callback/`  
   - Canlı: `https://SİTENİZ.com/oauth2callback/`
4. **Create** → açılan pencerede **DOWNLOAD JSON**.
5. İndirilen dosyayı proje **kök dizinine** (manage.py’nin yanına) koyun.  
   - İsim: `credentials.json` yapabilirsiniz veya `client_secret_xxx.apps.googleusercontent.com.json` olarak bırakın; sistem ikisini de arar.

### Adım 3: Tek Seferlik Yetkilendirme (“Google'a Bağlan”)

**Yöntem A – BAT dosyası (yerel):**

- Proje klasöründe **GOOGLE_MEET_BAGLAN.bat** dosyasına çift tıklayın (Django sunucusu çalışıyorken).
- Tarayıcı açılır; Google ile giriş yapıp **İzin ver** deyin.

**Yöntem B – Elle:**

- Tarayıcıda açın: **http://localhost:8000/google/oauth/start/**  
  (Canlı sitede: **https://SİTENİZ.com/google/oauth/start/**)
- Google ile giriş yapıp izin verin.

**Yöntem C – Yönetim panelinden:**

- **Yönetim Paneli** → **Site Ayarları** → **Google Meet** bölümünü açın.
- **“Google'a Bağlan”** butonuna tıklayın; aynı OAuth akışı başlar.

Yetkilendirme bitince “Google OAuth bağlantısı tamamlandı” mesajı gelir ve proje kökünde **token.pickle** oluşur. Bundan sonra **tekrar bağlanmanız gerekmez**.

### Adım 4: Site Ayarları (İsteğe Bağlı)

- **Yönetim Paneli** → **Site Ayarları** → **Google Meet**  
  - **Google Meet Aktif**: Açık  
  - **Otomatik Toplantı Oluştur**: Açık  
  - **Google Credentials Dosya Yolu**: Boş bırakabilirsiniz (sistem `credentials.json` veya `client_secret_*.json` bulur).  
  - **Google OAuth Redirect URI**: `http://localhost:8000/oauth2callback/` (veya canlı sitede `https://SİTENİZ.com/oauth2callback/`)  
- Kaydedin.

---

## 4. Service Account Yöntemi (İsteğe Bağlı – Hiç “Google'a Bağlan” Yok)

“Google'a Bağlan” butonunu hiç kullanmak istemiyorsanız:

1. Google Cloud Console’da **Credentials** → **+ CREATE CREDENTIALS** → **Service account** oluşturun.
2. Service account’a tıklayın → **Keys** → **Add Key** → **Create new key** → **JSON** indirin.
3. JSON içeriğinin **tamamını** kopyalayın.
4. **Yönetim Paneli** → **Site Ayarları** → **Google Meet**:  
   - **Otomatik bağlantı (Service Account)** kutusunu işaretleyin.  
   - **Service Account JSON** alanına yapıştırın.  
   - **Takvim ID / E-posta**: Meet’in oluşturulacağı takvimin e-postası (bu takvimi Service Account e-postasıyla paylaşmış olmalısınız).
5. **Kaydet**.

Bu yöntemde token.pickle veya “Google'a Bağlan” kullanılmaz.

---

## 5. Proje Kökündeki Dosyalar

| Dosya | Açıklama | Git’e eklenir mi? |
|-------|----------|-------------------|
| **credentials.json** | OAuth client JSON (Google’dan indirilen). | Hayır (.gitignore’da). |
| **client_secret_*.json** | Aynı dosyanın farklı isimle indirilmiş hali; sistem otomatik bulur. | Hayır. |
| **token.pickle** | OAuth sonrası oluşan token; tekrar bağlanmayı önler. | Hayır (.gitignore’da). |

Bu dosyaları **asla** Git’e eklemeyin; sunucu değişince yeni sunucuda yeniden kurulum (yukarıdaki Adım 2–3) gerekir.

---

## 6. Sorun Giderme

| Sorun | Olası neden | Ne yapılır? |
|-------|-------------|-------------|
| “Google Meet toplantısı oluşturulamadı” | Token yok veya credentials bulunamadı. | credentials.json’un proje kökünde olduğundan emin olun; ardından bir kez “Google'a Bağlan” yapın. |
| “Credentials dosyası bulunamadı” | JSON proje kökünde değil veya yanlış isimde. | Dosyayı manage.py ile aynı klasöre koyun; isim `credentials.json` veya `client_secret_*.json` olabilir. |
| Token süresi doldu / geçersiz | token.pickle silindi veya bozuldu. | token.pickle’ı silin; ardından tekrar “Google'a Bağlan” ile yetkilendirin. |
| Redirect URI uyuşmuyor | Google Console’daki redirect URI ile sitedeki farklı. | Console’da **Authorized redirect URIs**’e tam adresi ekleyin (örn. `http://localhost:8000/oauth2callback/`). |

---

## 7. Özet

- **Bir kez “Google'a Bağlan” yaptıysanız:** Admin’den tekrar tekrar bağlanmanız gerekmez; Meet linkleri otomatik oluşur.
- **Yeni kurulumda:** credentials.json’u proje köküne koyun → bir kez “Google'a Bağlan” (veya GOOGLE_MEET_BAGLAN.bat) → token.pickle oluşur, işlem biter.
- **İsterseniz:** Service Account ile hiç “Google'a Bağlan” kullanmadan tam otomatik kullanım mümkündür.

Daha fazla ayrıntı için: **GOOGLE_CALENDAR_API_KURULUM.md**, **GOOGLE_JSON_NASIL_ALINIR.md**.
