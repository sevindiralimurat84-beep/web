# Production Dağıtım Kontrol Listesi

Canlı ortama çıkmadan önce aşağıdaki maddeleri kontrol edin.

## Zorunlu

- [ ] **SECRET_KEY** ortam değişkeni set edildi (varsayılan değer production'da kullanılmamalı).
- [ ] **DEBUG=False** (ortam değişkeni `DEBUG=False`).
- [ ] **ALLOWED_HOSTS** doğru domain(ler) ile ayarlandı.
- [ ] Veritabanı yedeği alındı (ve gerekiyorsa migration’lar test ortamında denendi).
- [ ] `python manage.py collectstatic` çalıştırıldı; statik dosyalar sunuluyor.
- [ ] SSL/HTTPS kullanılıyor (gerekli güvenlik başlıkları settings’te DEBUG=False iken zaten etkin).

## Önerilen

- [ ] **515546** özel kodu: Production’da `ALLOW_BYPASS_CODE` set **edilmemeli** (özel kod devre dışı kalır).
- [ ] E-posta ayarları (SMTP) Site Ayarları veya ortam değişkenleri ile yapılandırıldı.
- [ ] **Log:** Log seviyesi (INFO/WARNING/ERROR) ve log dosyası konumu ayarlandı; log rotasyonu (logrotate vb.) yapılandırıldı. Ayrıntı: `LOG_IZLEME.md`.
- [ ] **Yedekleme:** Otomatik yedekleme (veritabanı / medya) varsa çalıştığı doğrulandı; geri yükleme prosedürü biliniyor. Ayrıntı: `YEDEKLEME.md`.
- [ ] **Statik/medya:** `collectstatic` sonrası statik dosyalar web sunucusu ile sunuluyor; medya yolu yazılabilir ve yedekleniyor.

## Kısa Ortam Değişkeni Özeti

| Değişken | Açıklama |
|----------|----------|
| `SECRET_KEY` | Django gizli anahtar (production’da mutlaka kendi değeriniz). |
| `DEBUG` | `False` (production). |
| `ALLOWED_HOSTS` | Virgülle ayrılmış izin verilen host’lar. |
| `ALLOW_BYPASS_CODE` | Production’da set edilmemeli (515546 kapalı). |
| `REDIS_URL` | Opsiyonel. Örn. `redis://127.0.0.1:6379/0`. Çoklu worker/sunucuda cache tutarlılığı için önerilir (`pip install redis`). |
