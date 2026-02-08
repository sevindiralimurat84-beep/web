# Google Meet için Yeni JSON Dosyası Nasıl Alınır?

İki yöntem var: **OAuth (tarayıcı ile bir kez “Google'a Bağlan”)** veya **Service Account (tam otomatik, OAuth yok)**.

---

## Yöntem 1: OAuth Client JSON (client_secret_xxx.json / credentials.json)

Bu dosyayı aldıktan sonra Yönetim Paneli’nde **“Google'a Bağlan”** ile bir kez yetkilendirme yaparsınız; sonra Meet linkleri otomatik oluşur.

### Adımlar

1. **https://console.cloud.google.com/** adresine gidin ve projenizi seçin (veya yeni proje oluşturun).

2. **Google Calendar API’yi açın**  
   Sol menü: **APIs & Services** → **Library** → “Google Calendar API” arayın → **Enable**.

3. **OAuth consent screen (izin ekranı)**  
   **APIs & Services** → **OAuth consent screen**  
   - Uygulama türü: **External**  
   - Gerekli alanları doldurup **Save**  
   - **Scopes** kısmında `https://www.googleapis.com/auth/calendar` ekleyin.  
   - **Test users** kısmına Meet’i kullanacak Google e-posta adresini ekleyin (Test modundaysa).

4. **Credentials (kimlik bilgileri)**  
   **APIs & Services** → **Credentials** → **+ CREATE CREDENTIALS** → **OAuth client ID**.

5. **Uygulama türü:** **Web application** seçin.

6. **Authorized redirect URIs** kısmına mutlaka ekleyin:  
   - Yerel: `http://localhost:8000/oauth2callback/`  
   - Canlı site: `https://SİTENİZ.com/oauth2callback/`  
   (Sonundaki `/` önemli.)

7. **Create** deyip açılan pencerede **DOWNLOAD JSON** (JSON indir) butonuna tıklayın.

8. İndirilen dosya genelde şöyle bir isimle gelir:  
   `client_secret_XXXXX....apps.googleusercontent.com.json`  
   Bu dosyayı proje köküne (manage.py’nin yanına) koyun. İsterseniz adını `credentials.json` yapabilirsiniz; sistem `credentials.json` veya `client_secret_*.json` dosyasını otomatik bulur.

9. Yönetim Paneli → Site Ayarları → **Google Meet** → **“Google'a Bağlan”** ile bir kez Google’da oturum açıp izin verin. Bundan sonra Meet linkleri otomatik oluşur.

---

## Yöntem 2: Service Account JSON (tam otomatik, “Google'a Bağlan” yok)

Bu yöntemde hiç tarayıcıyla “Google'a Bağlan” demeniz gerekmez; tek seferlik JSON’u Site Ayarları’na yapıştırırsınız.

### Adımlar

1. **https://console.cloud.google.com/** → projenizi seçin.

2. **Google Calendar API** açık olsun (Yöntem 1’deki gibi).

3. **APIs & Services** → **Credentials** → **+ CREATE CREDENTIALS** → **Service account**.

4. Service account’a bir isim verin (örn. “online-egitim-meet”) → **Create and Continue** → **Done**.

5. Oluşan service account satırına tıklayın → **Keys** sekmesi → **Add Key** → **Create new key** → **JSON** → **Create**.  
   JSON dosyası indirilir.

6. Bu JSON dosyasını metin editörüyle açın ve **içeriğin tamamını** kopyalayın.

7. **Yönetim Paneli** → **Site Ayarları** → **Google Meet**:  
   - **Otomatik bağlantı (Service Account)** kutusunu işaretleyin.  
   - **Service Account JSON** alanına kopyaladığınız JSON’u yapıştırın.  
   - **Takvim ID / E-posta**: Meet etkinliklerinin oluşturulacağı takvimin e-postasını yazın (örn. `dersler@okul.edu`).  
   Bu takvimi Google Calendar’da açıp **Ayarlar ve paylaşım** → **Belirli kişilerle paylaş** ile Service Account e-postasını (JSON içindeki `client_email`) ekleyin; yetki: **Etkinlikleri değiştirme**.

8. **Kaydet**.

Artık “Google'a Bağlan” kullanmadan Meet linkleri otomatik oluşur.

---

## Özet

| İhtiyaç                    | Kullanın                          | JSON nereden? |
|---------------------------|------------------------------------|----------------|
| Tarayıcıda bir kez bağlan | OAuth (Yöntem 1)                  | Credentials → OAuth client ID → **Download JSON** |
| Hiç bağlanmadan otomatik  | Service Account (Yöntem 2)        | Credentials → Service account → Keys → **Add key → JSON** |

İndirdiğiniz JSON dosyasını **asla Git’e eklemeyin**; `.gitignore` içinde `credentials.json`, `client_secret_*.json` ve `*.json` (gerekirse) olabilir.
