# Proje Değerlendirmesi ve Öneri Listesi

**Tarih:** 6 Şubat 2026  
**Kapsam:** Tüm proje — genel yapı, güvenlik, performans, bakım. **Yönetim arayüzü olarak yalnızca özel panel (`/yonetim/`) kullanılmaktadır; Django admin arayüzü kullanılmıyor.** Sadece öneri listesi; kod değişikliği yapılmadı.

---

## 1. Genel Yapı ve Mimari

| # | Öneri | Açıklama |
|---|--------|----------|
| 1.1 | **Büyük view dosyasını bölün** | `courses/views.py` çok sayıda view içeriyor. İş alanına göre modüllere bölmek (örn. `courses/views/course.py`, `exam.py`, `enrollment.py`, `bulk.py`) okunabilirlik ve bakımı kolaylaştırır. |
| 1.2 | **Site ayarları tek kaynaktan** | Site ayarları `ozal_online/panel_config.py` (SITE_SETTINGS_SECTIONS) içinde tanımlı. Alan listeleri ileride başka yerlerde de kullanılacaksa tek bir config modülü üzerinden beslenmesi tekrarları azaltır. |
| 1.3 | **Ortam bazlı ayırım** | `DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS` zaten ortam değişkeni kullanıyor. Production’da `DEBUG=False`, `SECRET_KEY` mutlaka env’den; gerekiyorsa `settings/base.py`, `development.py`, `production.py` ile ayırım netleştirilebilir. |

---

## 2. Yönetim Paneli (/yonetim/)

| # | Öneri | Açıklama |
|---|--------|----------|
| 2.1 | **Panel audit log kapsamı** | Panel üzerinden yapılan silme/düzenleme (örn. `/yonetim/.../delete/`, model change) işlemleri audit log’a alınabilir; böylece tüm yönetim işlemleri izlenir. |
| 2.2 | **Panel form validasyonu** | Panel formları (`model_form_factory` + PANEL_FORM_EXCLUDE) model seviyesinde; alan bazlı validasyon (min/max, format) eksik kalabilir. Kritik modellerde ModelForm subclass veya `clean_*` ile ek doğrulama eklenebilir. |
| 2.3 | **403 sayfası** | Panelde “Sadece Süper Admin” için düz metin 403 dönüyor. Ortak bir `templates/403.html` (ve gerekirse 404) kullanılıp aynı tasarım dilinde hata sayfası gösterilebilir. |

---

## 3. Güvenlik

| # | Öneri | Açıklama |
|---|--------|----------|
| 3.1 | **Şifre sıfırlama – kayıtsız e-posta** | Kayıtsız e-posta ile şifre sıfırlama isteğinde `User.DoesNotExist` 500 hatasına yol açabilir. `get()` yerine `filter().first()` + “Eğer bu e-posta kayıtlıysa…” mesajı ile hem güvenlik hem kullanıcı deneyimi iyileşir. |
| 3.2 | **515546 / backdoor** | Özel kod (515546) sadece DEBUG veya belirli bir ortam değişkeni (örn. `ALLOW_BYPASS_CODE`) ile açılsın; production’da kapalı olmalı. |
| 3.3 | **Rate limit – başarılı giriş sonrası** | Başarılı giriş/kayıt sonrası ilgili IP’nin rate limit sayacı sıfırlansın; böylece doğru şifreyle giren kullanıcı 1 dakika blok yemez. |
| 3.4 | **SECRET_KEY** | Production’da varsayılan SECRET_KEY kullanılmamalı; deploy checklist’te “SECRET_KEY set edildi” maddesi bulunsun. |
| 3.5 | **Ders oluşturma – inline materyal validasyonu** | Ders oluştururken eklenen materyaller (material_file_ vb.) CourseMaterialForm/file_validators’dan geçmiyorsa; aynı uzantı/boyut/içerik kuralları bu akışta da uygulanmalı. |
| 3.6 | **GET parametreleri – ValueError** | `int(grade_filter)`, `int(request.GET.get('page'))` gibi kullanımlar hatalı girdide 500’e düşebilir. Try/except veya `_safe_int` benzeri yardımcı kullanımı tüm kritik GET/POST sayı alanlarında yaygınlaştırılabilir. |
| 3.7 | **CSRF hata sayfası** | `security_settings.py`’deki `CSRF_FAILURE_VIEW` ana `settings.py`’de de atanmış; özel 403_csrf şablonu kullanılıyorsa tüm ortamlarda aynı view’a gidildiği doğrulanabilir. |

---

## 4. Performans

| # | Öneri | Açıklama |
|---|--------|----------|
| 4.1 | **Misafir öğrenci – ders listesi** | Tüm müsait dersler çekilip bellekte işleniyorsa; filtreleme (fakülte, bölüm, sınıf, tarih) ve “zamanı geçmemiş” koşulu veritabanında (Q) yapılıp sayfalama (Paginator) DB tarafında yapılabilir. |
| 4.2 | **student_exam_list – is_active** | Her sınav için sayfa açılışında `exam.save(update_fields=['is_active'])` yerine bu güncelleme periyodik bir management command veya cron ile yapılabilir; sayfa yanıt süresi düşer. |
| 4.3 | **Bildirim context processor** | Her sayfada bildirim sayısı ve son N bildirim sorgulanıyor. Sadece bildirim ikonu/ dropdown kullanılan sayfalarda çalıştırılabilir veya kısa TTL’li kullanıcı bazlı cache eklenebilir. |
| 4.4 | **Production cache** | Şu an LocMemCache; çoklu sunucu veya worker’da paylaşımlı cache (örn. Redis) kullanılması session ve rate limit tutarlılığı için önerilir. |
| 4.5 | **Panel dashboard istatistik sorguları** | Dashboard’da birden fazla `count()` / aggregate varsa tek sorgu veya cache ile azaltılabilir. |

---

## 5. Bakım, Test ve Kalite

| # | Öneri | Açıklama |
|---|--------|----------|
| 5.1 | **Unit / entegrasyon testleri** | `accounts/tests.py` ve `courses/tests.py` var; içerikleri genişletilebilir. Giriş, kayıt, şifre sıfırlama, sınav çakışması, panel yetkileri gibi kritik akışlar test altına alınabilir. |
| 5.2 | **Management command testi** | `set_superadmin`, `setup_admin_accounts` gibi komutlar için basit testler (ör. “kullanıcı yokken hata mesajı”, “varsa güncelleme”) yazılabilir. |
| 5.3 | **requirements sabitleme** | `requirements-mtu.txt` kullanılıyor; tüm bağımlılıklar versiyonlu (pin) olsun ki farklı ortamlarda aynı kurulum tekrarlanabilsin. |
| 5.4 | **.env örneği** | `.env.example` ile SECRET_KEY, DEBUG, ALLOWED_HOSTS, e-posta, Redis URL (kullanılacaksa) gibi değişkenler dokümante edilebilir; yeni geliştiriciler hızlı başlar. |
| 5.5 | **Linter / format** | Projede black, flake8, isort vb. kullanılıyorsa CI’da çalıştırılması; kullanılmıyorsa en azından kritik uygulamalarda tutarlı stil tercih edilebilir. |

---

## 6. Kullanıcı Deneyimi (UX) ve Arayüz

| # | Öneri | Açıklama |
|---|--------|----------|
| 6.1 | **Form hata mesajları** | Validasyon hatalarında alan bazlı mesajlar (Django form `errors`) template’te tutarlı şekilde gösterilsin; genel “Lütfen hataları düzeltin” yanında hangi alanda hata olduğu net olsun. |
| 6.2 | **Mobil uyumluluk** | Panel ve ana site şablonlarında viewport ve responsive sınıflar kontrol edilebilir; özellikle yönetim paneli ve sınav sayfaları mobilde kullanılacaksa test edilebilir. |
| 6.3 | **Erişilebilirlik (a11y)** | Form etiketleri (label-for), butonlarda aria-label, kontrast oranları ve klavye ile gezinme gözden geçirilebilir. |
| 6.4 | **Dil ve çeviri** | Sabit metinler `{% translate %}` / `gettext_lazy` ile işaretlenirse ileride çoklu dil eklemek kolaylaşır. |
| 6.5 | **Loading / işlem göstergesi** | Uzun süren işlemlerde (toplu ders, sınav kaydetme) kullanıcıya “işlem yapılıyor” göstergesi veya disable buton ile çift tıklama önlenebilir. |

---

## 7. Dokümantasyon ve Operasyon

| # | Öneri | Açıklama |
|---|--------|----------|
| 7.1 | **README güncelliği** | Kurulum adımları, ortam değişkenleri, çalıştırma (runserver / gunicorn), yönetim paneli URL’i ve varsa Google Meet/OAuth adımları README’de kısa ve güncel tutulabilir. |
| 7.2 | **Deploy checklist** | Production’a çıkmadan önce: DEBUG=False, SECRET_KEY, ALLOWED_HOSTS, static/media collect, veritabanı yedeği, log rotasyonu, SSL gibi maddeler tek sayfada listelenebilir. |
| 7.3 | **Log ve izleme** | Log seviyesi (INFO/WARNING/ERROR) ve log dosyası konumu production’da net olsun; isteğe bağlı Sentry/APM entegrasyonu düşünülebilir. |
| 7.4 | **Yedekleme** | Veritabanı ve önemli medya (veya DB medya) için otomatik yedekleme (SiteSettings’teki backup_* ayarları varsa kullanımı) ve geri yükleme prosedürü dokümante edilebilir. |

---

## 8. Özet Öncelik Matrisi

| Öncelik | Alan | Örnek öneriler |
|--------|------|------------------|
| **Yüksek** | Güvenlik | 3.1 Şifre sıfırlama 500 hatası, 3.2 Backdoor kapatma, 3.5 Materyal validasyonu, 3.4 SECRET_KEY |
| **Orta** | Mimari / Bakım | 1.1 View modüllere bölme, 2.1 Panel audit log, 4.1–4.3 Performans |
| **Düşük** | UX / Dokümantasyon | 6.1–6.5, 7.1–7.4, 5.1–5.5 Test ve .env.example |

Bu liste uygulama sırasında iş önceliğinize göre sıralanıp adım adım ele alınabilir; isterseniz belirli bir başlığı detaylandırabiliriz.
