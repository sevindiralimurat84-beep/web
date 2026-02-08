# Performans ve Güvenlik Raporu — Online Eğitim Projesi

**Tarih:** 6 Şubat 2026  
**Kapsam:** Performans (veritabanı, bellek, önbellek) ve güvenlik (kimlik doğrulama, yetkilendirme, girdi, dosya, yapılandırma). **Hiçbir kod değişikliği yapılmadı**, sadece tespitler raporlandı.

---

## 1. PERFORMANS

### 1.1 Veritabanı

#### Olumlu
- **select_related / prefetch_related:** Birçok view’da kullanılıyor (örn. `my_courses`, `teacher_panel`, `course_attendance`, `exam_list`, `exam_results`, `student_exam_list`, panel view’ları). İlişkili nesneler tek/ek sorgularda çekiliyor.
- **İndeksler:** Course, Enrollment, Attendance, Notification, Exam, Question, Answer, ExamResult, LogEntry, DbMediaFile modellerinde anlamlı alanlara index tanımlı; sorgu hızı destekleniyor.
- **Yoklama sayfası:** Daha önce yapılan düzeltmeyle N+1 kaldırılmış; toplu `values_list` ve bellek içi eşleştirme kullanılıyor.

#### İyileştirilebilir
- **Misafir öğrenci “tüm müsait dersler”:** `my_courses` içinde misafir öğrenci için `Course.objects.all().exclude(is_finished=True)` çalıştırılıp sonuç `list()` ile belleğe alınıyor. Ders sayısı çok artarsa bellek ve ilk yanıt süresi artar. Filtreleme (fakülte, bölüm, sınıf, tarih) ve “zamanı geçmemiş” koşulu veritabanında (Q ile) yapılıp sayfalama DB tarafında yapılabilir.
- **student_exam_list – is_active güncellemesi:** Sayfadaki her sınav için döngüde `exam.save(update_fields=['is_active'])` çağrılıyor. Sayfa başına 10 sınav için 10 UPDATE. Bu güncelleme isteğe bağlı bir cron/management command ile periyodik yapılabilir; sayfa açılışında zorunlu olmayabilir.
- **Context processor – bildirimler:** `courses.context_processors.notifications` her sayfada `request.user.notifications.filter(is_read=False).count()` ve `order_by('-created_at')[:10]` çalıştırıyor. Giriş yapmış her istekte 2 ek sorgu. Yoğun trafikte önbellek (ör. kullanıcı bazlı, kısa TTL) veya sadece bildirim ikonu olan sayfalarda sorgulama düşünülebilir.
- **Panel / istatistik sorguları:** Yönetim paneli dashboard ve listelerde birden fazla count/aggregate sorgusu olabilir. Gerekirse tek bir özet sorgu veya cache ile hafifletilebilir.

### 1.2 Önbellek
- **CACHES:** `LocMemCache` kullanılıyor; rate limit ve session (cached_db) için uygun. Production’da tek sunucu dışında paylaşımlı cache (örn. Redis) önerilir.
- **Session:** `SESSION_ENGINE = cached_db`; oturum hem DB hem cache’te. Performans açısından olumlu.
- **Sayfa/veri cache:** Liste/detay sayfaları için view veya template fragment cache tanımlı değil; ihtiyaç halinde eklenebilir.

### 1.3 Bellek ve yanıt süresi
- **Bulk / list:** Misafir öğrenci ders listesi (yukarıda), büyük CSV/Excel import’ları (satır satır işleme zaten var; dosya boyutu 5MB ile sınırlı) makul. Genel olarak sayfalama (Paginator) kullanılıyor.
- **Medya:** Dosyalar DB’de (DbMediaFile) veya diskte; büyük dosya servisi `FileResponse` ile stream edilebilir (mevcut yapı uygun).

### 1.4 Özet – Performans öncelikleri
| Konu | Öncelik | Öneri |
|------|--------|--------|
| Misafir ders listesi – tüm dersler bellekte | Orta | Filtre + “zamanı geçmemiş” ve sayfalama DB’de |
| student_exam_list – her sınav için UPDATE | Düşük | is_active güncellemesi cron/command’a taşınabilir |
| Context processor – her sayfada bildirim sorguları | Düşük | Sadece gerekli sayfalarda veya kısa TTL cache |
| Production cache | Bilgi | Redis (veya paylaşımlı cache) önerilir |

---

## 2. GÜVENLİK

### 2.1 Kimlik doğrulama ve oturum
- **AUTH_USER_MODEL:** Özel User (email ile giriş); şifre doğrulama ve hash (Argon2 öncelikli) kullanılıyor.
- **Session:** HttpOnly, süre (SESSION_COOKIE_AGE), tarayıcı kapatınca sona erme, DEBUG dışında Secure cookie ayarları mevcut.
- **Rate limit:** Giriş/kayıt sayfalarında POST için dakikada 20 istek; başarılı giriş/kayıtta sayaç sıfırlanıyor (daha önce düzeltildi).
- **515546:** Sadece DEBUG veya ALLOW_BYPASS_CODE=true iken kabul ediliyor; production’da kapalı tutulabilir.

### 2.2 Yetkilendirme
- **View’lar:** Öğretmen/öğrenci/misafir ayrımı ve `course.teacher == request.user`, `Enrollment` (APPROVED) kontrolleri tutarlı kullanılıyor.
- **get_object_or_404(..., teacher=request.user):** Ders/materyal/sınav güncelleme sayfalarında yetki filtresi var.
- **Panel:** Staff-only decorator ve `/yonetim/` yönlendirmesi kullanılıyor.

### 2.3 CSRF ve XSS
- **CSRF:** Middleware ve cookie/session ayarları açık; form’larda token kullanımı Django standart.
- **security_settings.py:** `CSRF_FAILURE_VIEW = 'ozal_online.views.csrf_failure'` tanımlı; ana `settings.py` bu dosyayı import etmiyorsa bu view devreye girmeyebilir. Production’da özel CSRF hata sayfası isteniyorsa settings’te bu view atanmalı.
- **XSS:** Template’lerde çıktılar escape ediliyor (Django varsayılanı); SECURE_BROWSER_XSS_FILTER ve X-Content-Type-Options başlıkları ayarlı.

### 2.4 Girdi doğrulama ve hata yönetimi
- **int(grade_filter) / int(request.POST.get(...)):** `my_courses` ve `teacher_panel` içinde `int(grade_filter)` kullanılıyor; GET parametresi geçersiz (örn. boş veya harf) olursa `ValueError` oluşur. Try/except veya `grade_filter.isdigit()` kontrolü ile 500 hatası önlenebilir.
- **Sınav oluşturma/düzenleme:** `duration`, `total_questions`, `passing_score`, `answer_count`, `correct_answer` için `int(...)` kullanılıyor; hatalı POST’ta yine ValueError riski var. Form/clean ile doğrulama veya try/except önerilir.
- **Genel:** Form’lar (CourseCreateForm, CourseMaterialForm, vb.) büyük oranda ModelForm/clean kullanıyor; doğrudan `request.POST.get` ile kritik alanlarda ek doğrulama veya hata yakalama faydalı olur.

### 2.5 Dosya yükleme
- **upload_material:** `CourseMaterialForm` ve `file_validators` (uzantı, boyut, basit içerik kontrolü) kullanılıyor; tehlikeli uzantılar listesi var. Güvenli.
- **create_course – inline materyal:** Ders oluştururken eklenen materyaller (material_title_, material_file_ vb.) `CourseMaterial.objects.create(...)` ile kaydediliyor; bu akış **CourseMaterialForm ve file_validators’dan geçmiyor**. Kötü niyetli veya hatalı dosya (uzantı/boyut/içerik) yüklenebilir. Aynı validatörlerin bu akışta da (form veya manuel çağrı ile) uygulanması önerilir.
- **BulkCourseCreateForm:** Sadece CSV/Excel; uzantı ve 5MB sınırı var. İçerik parse edilirken hata yönetimi mevcut.

### 2.6 Hassas veri ve yapılandırma
- **SECRET_KEY:** `os.environ.get('SECRET_KEY', ...)` ile varsayılan değer kullanılıyor; production’da mutlaka ortam değişkeni ile verilmeli, varsayılan kullanılmamalı.
- **E-posta şifresi:** Artık settings’te sabit şifre yok; SiteSettings veya env kullanılıyor (daha önce düzeltildi).
- **SiteSettings:** E-posta şifresi, API anahtarları vb. DB’de; yalnızca özel yönetim paneli (`/yonetim/`) üzerinden erişim. Production’da DB yedeği ve erişim logları düşünülmeli.
- **Loglama:** Audit log’da request path, POST keys (ilk 50) tutuluyor; şifre veya token alanları loglanmıyor. Genel olarak hassas alanlar korunuyor.

### 2.7 SQL / komut enjeksiyonu
- **ORM:** Kritik işlemler Django ORM ile yapılıyor; raw SQL veya `extra()` kullanımı rapor kapsamında tespit edilmedi. Kullanıcı girdisi doğrudan SQL’e eklenmiyorsa risk düşük.

### 2.8 Diğer
- **OAuth state:** Google OAuth’ta state ve redirect_uri session’da; callback’te state kontrolü yapılıyor. Replay/CSRF riski azaltılmış.
- **Dosya servisi:** `media_file` ve `serve_file` path’leri normalize ediliyor; `safe_join` ve DB/disk fallback ile path traversal riski sınırlı. Dosya kapatma (with open) daha önce düzeltildi.
- **Argon2:** İlk sırada tanımlı; ortamda argon2-cffi yüklü olmalı (Django dokümantasyonu). Yoksa Django bir sonraki hasher’a düşer.

---

## 3. ÖZET TABLOLAR

### Performans
| Alan | Durum | Not |
|------|--------|-----|
| select_related / prefetch_related | İyi | Birçok view’da kullanılıyor |
| İndeksler | İyi | Modellerde anlamlı index’ler var |
| Yoklama N+1 | İyi | Toplu sorgu ile çözülmüş |
| Misafir ders listesi | Orta | Tüm dersler bellekte; DB filtre + sayfalama önerilir |
| student_exam_list is_active | Düşük | Sayfa başına çok UPDATE; cron’a taşınabilir |
| Context processor sorguları | Düşük | Her sayfada bildirim sorguları |
| Cache | Bilgi | Production’da Redis önerilir |

### Güvenlik
| Alan | Durum | Not |
|------|--------|-----|
| Oturum / rate limit / bypass kodu | İyi | Ayarlar ve 515546 kısıtı uygun |
| Yetkilendirme (view) | İyi | Rol ve nesne bazlı kontroller var |
| CSRF / XSS başlıkları | İyi | Middleware ve header’lar ayarlı |
| CSRF_FAILURE_VIEW | Düşük | security_settings import edilmiyorsa view atanmıyor |
| int(grade_filter) / int(POST) | Orta | ValueError → 500; doğrulama veya try/except |
| create_course inline materyal | Orta | Dosya validatörü uygulanmıyor |
| SECRET_KEY production | Orta | Env’den zorunlu alınmalı |
| Dosya validatörü (upload_material) | İyi | Uzantı, boyut, içerik kontrolü var |

---

## 4. ÖNCELİKLENDİRME (Öneri)

**Yüksek:**  
- create_course sırasında yüklenen inline materyallere aynı dosya validatörlerinin (uzantı, boyut, tehlikeli uzantı, basit içerik) uygulanması.  
- Production’da SECRET_KEY’in sadece ortam değişkeninden alınması.

**Orta:**  
- GET/POST’tan alınan sayısal parametrelerde (grade_filter, duration, total_questions vb.) ValueError’a karşı koruma (form validation veya try/except).  
- Misafir öğrenci “tüm müsait dersler” listesinin veritabanı filtreleri ve sayfalama ile hafifletilmesi.

**Düşük / Bilgi:**  
- CSRF_FAILURE_VIEW’ın gerçekten kullanılması (settings import veya doğrudan atama).  
- student_exam_list’te is_active güncellemesinin periyodik göreve taşınması.  
- Production’da Redis (veya paylaşımlı cache) ve gerekirse DB olarak PostgreSQL kullanımı.

Bu rapor yalnızca inceleme amaçlıdır; kodda değişiklik yapılmamıştır.
