# Yedekleme ve Geri Yükleme

Veritabanı ve önemli medya (veya DB medya) için yedekleme ayarları ve geri yükleme prosedürü. Veri kaybı olmadan ve genel yapıyı bozmadan uygulanabilir.

---

## 1. Site Ayarlarındaki Yedekleme Alanları

Yönetim Paneli → Site Ayarları içinde **Yedekleme** bölümünde aşağıdaki alanlar bulunur (SiteSettings modeli):

| Ayar | Açıklama |
|------|----------|
| **Otomatik Yedekleme** | Açık/kapalı |
| **Yedekleme Sıklığı** | Günlük / Haftalık / Aylık |
| **Yedek Saklama Süresi (Gün)** | Eski yedeklerin silinme süresi (örn. 30) |

Bu ayarlar, otomatik yedekleme **uygulaması** (cron/script) tarafından okunabilir. Projede hazır bir “yedekleme job”ı yoksa, aşağıdaki prosedür ve örnek script ile kendi job’ınızı oluşturabilirsiniz.

---

## 2. Veritabanı Yedeği (Manuel)

### SQLite (varsayılan)

```bash
# Yedek al
copy db.sqlite3 db.sqlite3.backup_%date:~-4,4%%date:~-10,2%%date:~-7,2%
# Linux/Mac: cp db.sqlite3 db.sqlite3.backup_$(date +%Y%m%d)
```

### PostgreSQL / MySQL

`pg_dump` veya `mysqldump` ile düzenli yedek alın; yedek dosyasını güvenli bir dizine ve isteğe bağlı olarak uzak sunucuya kopyalayın.

---

## 3. Medya / Yükleme Dosyaları

- **Disk medya:** `MEDIA_ROOT` dizinini (örn. `media/`) arşivleyip yedekleyin (zip + tarih etiketi).
- **DB medya:** Bu projede medya veritabanında (DBMediaFile) saklanıyorsa, veritabanı yedeği medyayı da kapsar. Ayrıca dosya tablosunu düzenli yedeklemek yeterlidir.

---

## 4. Otomatik Yedekleme (Örnek Yaklaşım)

1. **Cron / Görev Zamanlayıcı** ile günlük/haftalık çalışan bir script tanımlayın.
2. Script:
   - Veritabanı yedeğini alır (sqlite copy veya pg_dump/mysqldump).
   - İsteğe bağlı: `MEDIA_ROOT` veya ilgili medya dizinini arşivler.
   - Yedekleri `backups/` veya sunucuda tanımlı bir dizine tarih etiketli kaydeder.
   - SiteSettings’teki **Yedek Saklama Süresi** değerine göre eski yedekleri silebilir (kendi mantığınızı yazın).

Örnek (Windows batch, SQLite):

```bat
set BACKUP_DIR=C:\backups\ozal
set RETENTION_DAYS=30
xcopy /Y db.sqlite3 "%BACKUP_DIR%\db_%date:~-4,4%%date:~-10,2%%date:~-7,2%.sqlite3"
```

---

## 5. Geri Yükleme Prosedürü

1. **Uygulamayı durdurun** (web sunucusu / gunicorn vb.).
2. **Veritabanı:** Yedek dosyayı `db.sqlite3` (veya kullandığınız DB dosyası) üzerine kopyalayın; veya PostgreSQL/MySQL’de ilgili restore komutunu çalıştırın.
3. **Medya:** Disk medya kullanıyorsanız, medya yedeğini `MEDIA_ROOT` dizinine açın.
4. **Uygulamayı başlatın** ve giriş / kritik sayfaları test edin.
5. Gerekirse migration’ları kontrol edin: `python manage.py showmigrations`.

---

## 6. Özet

| Konu | Açıklama |
|------|----------|
| Site ayarları | backup_enabled, backup_frequency, backup_retention_days (otomatik job tarafından kullanılabilir) |
| Veritabanı yedeği | SQLite: dosya kopyası; PG/MySQL: pg_dump / mysqldump |
| Medya | MEDIA_ROOT arşivi veya DB yedeği (DB medya kullanılıyorsa) |
| Geri yükleme | Uygulama durdur → DB/medya yedeğini yerine koy → uygulama başlat → test |

Bu adımlar mevcut yapıyı ve veriyi koruyacak şekilde uygulanabilir.
