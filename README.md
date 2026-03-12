# Online Eğitim Platformu

Üniversite ve eğitim kurumları için ders yönetimi, canlı ders, materyal paylaşımı, sınav ve ödev takibini tek platformda toplayan kapsamlı bir web uygulamasıdır.

---

## Genel Amaç

Bu proje; akademisyenlerin ders açması, öğrencilerin derse kaydolması, canlı derse katılması, materyal ve ödev takibi yapması ile sınavlara girmesini sağlamak amacıyla geliştirilmiştir. Yönetim paneli, site ayarları ve e-posta entegrasyonu ile kurumsal kullanıma uygun, tek bir çatı altında çalışacak şekilde tasarlanmıştır.

---

## Çözülen Problemler

* **Dinamik Araçlar:** Ders, duyuru, materyal, sınav ve ödevlerin farklı sistemlerde tutulması zorunluluğu ortadan kaldırılarak hepsi tek uygulamada toplandı.
* **Canlı Ders Linki:** Ders saati geldiğinde Google Meet linki otomatik veya manuel olarak atanabilir; öğrenci karmaşa yaşamadan tek yerden katılır.
* **Yetki ve Kısıtlamalar:** Akademisyen sadece atandığı fakülte/bölümlerde ders açabilir; öğrenci kayıtları onay süreciyle güvenli bir şekilde yönetilir.
* **İzlenebilirlik:** Yoklama, materyal indirme ve ders kaydı izleme logları tutulur; böylece denetim ve raporlama süreçleri kolaylaşır.
* **Güvenlik:** Giriş işlemleri tek sayfada toplanır, istek sınırı (rate limiting) ve güvenlik başlıkları ile temel koruma sağlanır.

---

## Temel Özellikler

### Roller ve Erişim
* **Öğrenci:** Derse katılım talebi gönderme, onaylı derslere erişim, materyal indirme, ödev teslimi, sınav çözme, yoklama görüntüleme.
* **Akademisyen:** Ders oluşturma/düzenleme, duyuru yayınlama, materyal yükleme, yoklama alma, ödev/sınav oluşturma ve değerlendirme, ders kaydı yükleme.
* **Ek Akademisyen:** Ana akademisyenin davet ettiği derslerde aynı yönetim yetkilerine sahip olma.
* **Yönetici (Personel/Süper Kullanıcı):** Yönetim paneline erişim, kullanıcı ve site ayarları yönetimi, log takibi, toplu ders ekleme işlemleri.

### Ders Yönetimi
* Dönem ve müfredat dersi seçimi; fakülte/bölüm/sınıf bazlı kısıtlamalar (çoklu bölüm ve sınıf desteği).
* Ders kodu ile katılım; onay bekleyen ve onaylı kayıtların ayrıştırılması.
* Ders başlatma/bitirme esnekliği: "Saat gelince başlat", manuel "Başlat" butonu veya özel Meet linki ekleme.

### Canlı Ders ve Google Entegrasyonu
* Google OAuth veya Hizmet Hesabı ile Takvim API entegrasyonu; ders başlatıldığında otomatik Google Meet linki oluşturma.
* İsteğe bağlı olarak manuel Meet veya farklı toplantı linki girişi.
* Öğrencinin "Derse katıl" butonu ile linke gidip yoklamaya otomatik olarak işlenmesi.

### Materyaller ve Kayıtlar
* Video, PDF, slayt, doküman ve görsel yükleme; indirme loglarının (IP, tarayıcı bilgisi) tutulması.
* Geçmiş ders kayıtlarının (video) sisteme yüklenmesi ve izlenme loglarının takibi.

### Duyurular ve Bildirimler
* Ders bazlı özel duyurular veya toplu duyuru (bölüm/sınıf hedef kitle) gönderimi.
* Detaylı bildirim sistemi (okundu işaretleme, silme, hepsini oku seçenekleri).

### Sınav ve Ödev Modülleri
* **Sınav:** Sınav oluşturma, soru ekleme/düzenleme. Öğrencinin sınava girip cevapları göndermesi; akademisyenin puanlaması ve sonuçları indirmesi.
* **Ödev:** Ders veya kişi (bölüm/sınıf) bazlı ödev ataması; teslim tarihi belirleme ve materyal ekleme. Öğrencinin dosya teslimi yapması; akademisyenin teslimleri görüntülemesi ve indirmesi.

### Yönetim Paneli
* Tekil giriş sayfası (`/hesap/giris/`); `/admin/` rotasının güvenlik amacıyla `/yonetim/` adresine yönlendirilmesi.
* Site ayarları (e-posta, Google API, log temizleme vb.), kullanıcı yönetimi, istatistikler ve log API'leri.

---

## Kullanılan Teknolojiler

| Alan | Teknoloji |
| :--- | :--- |
| **Sunucu Tarafı** | Python 3.10+ |
| **Web Çatısı (Framework)** | Django 5.x |
| **API (İç Kullanım)** | Django REST Framework |
| **Veritabanı** | SQLite (Geliştirme); PostgreSQL vb. (Canlı ortam için önerilen) |
| **Ön Yüz / Şablon** | Django Templates, Bootstrap 5, Crispy Forms |
| **Kimlik Doğrulama** | Django Auth (E-posta ile giriş), Argon2/PBKDF2 |
| **Canlı Ders / Takvim** | Google Takvim API, Google Meet (OAuth veya Hizmet Hesabı) |
| **E-posta** | SMTP (Site Ayarları üzerinden veya ortam değişkenleri ile) |
| **Önbellek (Cache)** | LocMemCache (Varsayılan); Redis (Canlı ortam için önerilen) |
| **Sunucu (Canlı Ortam)** | Gunicorn |

---

## Kurulum

### Gereksinimler
* Python 3.10 veya 3.12
* `pip` paket yöneticisi
 

### 1. Projeyi klonlayın ve dizine girin
```bash
cd online-egitim-projesi
```

### 2. Sanal ortam (virtual environment) oluşturup etkinleştirin
**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows (CMD):**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Bağımlılıkları yükleyin
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Ortam ayarlarını hazırlayın
Proje kökünde `.env.example` dosyasını `.env` olarak kopyalayın ve degerleri kendi ortamınıza göre düzenleyin (gizli bilgileri bu dosyada tutmayın; sadece yerel/test için kullanın).

**Windows:**
```cmd
copy .env.example .env
```

**Linux / macOS:**
```bash
cp .env.example .env
```

`.env` içinde en az şunları ayarlayın:
- `SECRET_KEY`  google , rastgele bir anahtar (çr. 50+ karakter).
- `DEBUG`  Geliştirme için `True`, canlı ortam için `False`.
- `ALLOWED_HOSTS`  Virgülle ayrılmış izin verilen sunucu adları (ör. `localhost,127.0.0.1`).

### 5. Veritabanı göçlerini (migrations) çalıştırın
```bash
python manage.py migrate
```

### 6. Süper kullanıcı (Admin) oluşturun
```bash
python manage.py createsuperuser
```
(Sisteme e-posta ve şifre ile giriş yapılır; varsayılan kullanıcı adı alanı kullanılmaz.)

### 7.Statik dosyaları toplayın (Yalnızca canlı ortam için)
```bash
python manage.py collectstatic --noinput
```
Geliştirmede `DEBUG=True` iken gerekmez.

---

## Çalıştırma

### Geliştirme Sunucusu
```bash
python manage.py runserver
```
Tarayıcıda: **http://127.0.0.1:8000/**

- Ana sayfa: `http://127.0.0.1:8000/`
- Giriş: `http://127.0.0.1:8000/hesap/giris/`
- Yönetim paneli: `http://127.0.0.1:8000/yonetim/` (Personel/Admin yetkisi gerekir)
- Dersler: `http://127.0.0.1:8000/kurs/`

### Canlı Ortam (Örnek Kullanım)
Gunicorn ile:
```bash
gunicorn --bind 0.0.0.0:8000 --workers 2 ozal_online.wsgi:application
```
öncesinde `DEBUG=False`, `SECRET_KEY` ve `ALLOWED_HOSTS` ortam değişkenlerini mutlaka ayarlayın.

---

## Ortam Değişkenleri (.env)

GAşağıdaki tablo, projede kullanılan temel yapılandırma değişkenlerini açıklamaktadır. Gerçek değerleri yalnızca .env dosyasında veya sunucunun ortam değişkenlerinde saklayın. .env dosyasını asla Git deposuna (commit) eklemeyin.

| Değişken | Zorunlu | Açıklama |
|----------|--------|----------|
| `SECRET_KEY` | Canlı ortamda evet | Django gizli anahtarı; uzun ve rastgele olmalı. |
| `DEBUG` | Hayır | `True` (geliştirme) / `False` (canlı ortam). |
| `ALLOWED_HOSTS` | Hayır | Virgülle ayrılmış sunucu adı listesi (ör. `localhost,127.0.0.1`). |
| `EMAIL_HOST` | Hayır | SMTP sunucusu (ör. `smtp.gmail.com`). Site Ayarları'ndan da verilebilir. |
| `EMAIL_PORT` | Hayır | SMTP portu (ör. `587`). |
| `EMAIL_USE_TLS` | Hayır  | `True` / `False`. |
| `EMAIL_HOST_USER` | Hayır | SMTP kullanıcı adı (e-posta). |
| `EMAIL_HOST_PASSWORD` | Hayır  | SMTP şifresi; güvenli yerde tutulmal?. |
| `DEFAULT_FROM_EMAIL` | Hayır  | Gönderen e-posta adresi. |
| `REDIS_URL` | Hayır  | istege baglı Redis (ör. `redis://127.0.0.1:6379/0`). Verilmezse LocMemCache kullanılır. |
| `ALLOW_BYPASS_CODE` | Hayır  | Sadece test için; canlı ortamda kullanılmamalı. |

**Not:**  Google Meet için gerekli OAuth veya Hizmet Hesabı (Service Account) kimlik bilgileri yönetim paneli üzerinden yapılandırılır. İndirilen kimlik dosyaları (credentials.json, token.pickle vb.) proje dizininde güvenli bir şekilde saklanmalı ve .gitignore dosyasına eklenerek Git'e gönderilmesi engellenmelidir.
---

## Proje Yapısı (Özet)

```
online-egitim-projesi/
??? manage.py
??? requirements.txt
??? .env.example          # Örnek değişkenler (Geliştirici tarafından .env yapılır)
??? accounts/             # Kullanıcı modelleri, giriş işlemleri, roller, öğrenci profili
??? courses/              # Ders işleyişi, kayıt, materyal, sınav, ödev, duyuru, Google API
??? ozal_online/          # Ana proje dizini: temel ayarlar, URL rotaları, site ayarları
??? templates/            # Genel HTML şablonları
??? static/               # CSS, JS ve resim gibi statik dosyalar
??? media/                # Kullanıcılar tarafından yüklenen dosyalar
```

---

## Lisans ve Katkı

Bu proje kurumsal ve akademik kullanım için geliştirilmiştir. Kaynak kodları üzerinde yapılacak değişiklikler ve yeni geliştirmeler, proje sahibiyle uyum içinde gerçekleştirilmelidir.