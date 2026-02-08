# Log ve İzleme

Production ortamında log seviyesi ve log dosyası konumunun net olması için bu doküman hazırlanmıştır. Veri kaybı olmadan ve genel yapıyı bozmadan uygulanabilir.

---

## 1. Ortam Değişkenleri (Production)

`ozal_online/settings/production.py` içinde aşağıdaki değişkenler okunur:

| Değişken | Açıklama | Örnek |
|----------|----------|--------|
| **LOG_LEVEL** | Log seviyesi | `INFO`, `WARNING`, `ERROR` (varsayılan: `WARNING`) |
| **LOG_DIR** | Log dosyasının yazılacağı dizin | `/var/log/ozal` veya `C:\logs\ozal` |

- **LOG_DIR** set **edilmezse** Django varsayılan log davranışını kullanır (konsol vb.).
- **LOG_DIR** set **edilirse** ilgili dizinde `django.log` dosyası oluşturulur ve root logger bu dosyaya yazar.

Örnek (.env veya sistem ortamı):

```bash
LOG_LEVEL=INFO
LOG_DIR=/var/log/ozal
```

Windows örnek:

```bat
set LOG_LEVEL=WARNING
set LOG_DIR=C:\logs\ozal
```

---

## 2. Log Rotasyonu

Log dosyasının sınırsız büyümesini önlemek için sunucu tarafında rotasyon yapılandırılmalıdır.

### Linux (logrotate)

Örnek `/etc/logrotate.d/ozal`:

```
/var/log/ozal/django.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    create 640 www-data www-data
}
```

### Windows

Görev Zamanlayıcı ile periyodik arşivleme veya PowerShell scripti ile eski logları taşıyıp silebilirsiniz.

---

## 3. Sentry / APM (İsteğe Bağlı)

Hata takibi veya performans izleme için:

- **Sentry:** `pip install sentry-sdk`, `settings/production.py` içinde `sentry_sdk.init(...)` ile DSN ayarlanabilir.
- **APM:** New Relic, Datadog vb. kullanılacaksa ilgili agent kurulumu ve Django entegrasyonu ayrı dokümanda anlatılabilir.

Bu projede varsayılan olarak Sentry/APM eklenmemiştir; ihtiyaç halinde eklenebilir.

---

## 4. Özet

- Production’da **LOG_LEVEL** ve **LOG_DIR** ile log seviyesi ve dosya konumu netleştirilir.
- Log rotasyonu sunucu (logrotate vb.) ile yapılır.
- İsteğe bağlı Sentry/APM entegrasyonu dokümante edilerek eklenebilir.
