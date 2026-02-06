# Proje Fonksiyon ve Mantık Raporu — Online Eğitim Projesi

**Tarih:** 6 Şubat 2026  
**Kapsam:** Tüm proje (ozal_online, accounts, courses) — fonksiyonlar ve iş mantığı incelendi. **Değişiklik yapılmadı**, sadece tespitler raporlandı.

---

## 1. Genel Mimari Özeti

- **Ana proje:** `ozal_online` (settings, URL, middleware, site ayarları, medya/DB storage, OAuth).
- **Uygulamalar:** `accounts` (kullanıcı, giriş/kayıt/şifre sıfırlama, profil), `courses` (ders, kayıt, yoklama, materyal, sınav).
- **Yönetim:** Django admin yerine özel panel (`/yonetim/`) kullanılıyor; staff girişi `/admin/login` → `/yonetim/giris/` yönlendirmesi ile.

---

## 2. Güvenlik ve Hata Yönetimi

### 2.1 Kritik: Şifre sıfırlama — kayıtsız e-posta

**Dosya:** `accounts/views.py` — `password_reset_request`

- `form.is_valid()` sonrası `user = User.objects.get(email=email)` kullanılıyor.
- E-posta veritabanında yoksa `User.DoesNotExist` oluşur ve **500 Internal Server Error** döner.
- **Öneri:** `get()` yerine `filter(email=email).first()` kullanıp `user` yoksa da aynı başarı mesajı ile devam etmek (e-posta varlığını açığa vurmamak iyi bir pratiktir).

### 2.2 Kritik: E-posta ayarları ve hassas bilgi

**Dosya:** `ozal_online/settings.py` (satır 209–237)

- `SiteSettings` import/yükleme `try/except` ile yapılıyor; `except` bloğu **bare `except:`** ve tüm hataları yutuyor.
- **except** içinde **sabit e-posta ve uygulama şifresi** (Gmail) yazılı; bu bilgi repoda veya deploy ortamında görünmemeli.
- **Öneri:** `except Exception:` kullanmak, hassas değerleri ortam değişkeninden almak; yoksa boş/varsayılan (ör. console backend) kullanmak.

### 2.3 Özel / backdoor kodlar

**Dosya:** `accounts/views.py`

- Kayıt: `code == '515546'` ile e-posta doğrulaması atlanıyor, şifresiz adımda bile `code_verified` set ediliyor.
- Şifre sıfırlama: `515546` kodu veritabanındaki kodu atlayıp doğrudan şifre sıfırlama sayfasına götürüyor.
- **Öneri:** Bu kodlar sadece geliştirme/test ortamında ve ortam değişkeni ile açılıp kapatılmalı; production’da kapalı olmalı.

### 2.4 Rate limit — başarılı girişte sıfırlanmıyor

**Dosya:** `ozal_online/middleware.py` — `RateLimitMiddleware`

- Sadece login/register **POST** istekleri sayılıyor; başarılı giriş sonrası sayaç düşürülmüyor.
- Aynı IP 20 başarısız denemeden sonra 1 dakika blokeli; blok bitene kadar başarılı giriş de reddedilir (kullanıcı deneyimi).
- **Öneri:** Başarılı giriş/kayıt response’unda ilgili IP için cache key’i silmek.

---

## 3. İş Mantığı ve Tutarlılık

### 3.1 Ders zamanı kontrolü

**Dosya:** `courses/templatetags/date_filters.py`

- `is_course_time_passed`: `course_date` + `schedule`’daki bitiş saati parse ediliyor; saat formatı bulunamazsa sadece `course_date < today` kullanılıyor. Mantık tutarlı.
- `is_course_start_time_reached`: Başlangıç saati aynı regex ile alınıyor; ders tarihi bugün değilse False. Doğru.

### 3.2 Misafir öğrenci — materyal erişimi

**Dosya:** `courses/views.py` — `view_material`

- Öğrenci için: enrollment (APPROVED) + **profil (faculty, department, grade)** ders kısıtlarıyla eşleşmeli.
- **GUEST_STUDENT** genelde farklı üniversite/bölüm; `profile.faculty/department/grade` dersle uyuşmayabilir ve **403** alır. Yani misafir öğrenci onaylı olsa bile materyale erişemeyebilir.
- **Öneri:** İş kuralı netleştirilmeli: “Sadece bölüm eşleşen öğrenciler materyal görsün” ise mevcut mantık doğru; “Kayıtlı (onaylı) herkes görsün” ise misafir için ayrı bir koşul (ör. sadece enrollment) eklenmeli.

### 3.3 Sınav süresi ve puan

**Dosya:** `courses/views.py` — `take_exam`, `ExamResult`

- Süre kontrolü **sadece** `exam.end_date` ile yapılıyor; `duration` (dakika) sonuç hesaplamada veya client’ta kullanılmıyor. Başlangıç = sınav açıldığı an, bitiş = `end_date`. Tutarlı.
- Puan: `(correct / total * 100)` ile hesaplanıyor; `ExamResult.calculate_score()` metodu modelde var ama view’da **çağrılmıyor** (score/is_passed doğrudan set ediliyor). Dead code değilse ileride tek yerden hesaplama için kullanılabilir; şu an tutarlılık açısından sorun yok.

### 3.4 Sınav listesi — is_active güncellemesi

**Dosya:** `courses/views.py` — `student_exam_list`

- Sayfada listelenen her sınav için `start_date <= now <= end_date` ve `now > end_date` / `now < start_date` kontrolü yapılıp `exam.is_active` ve `exam.save(update_fields=['is_active'])` çağrılıyor.
- Bu işlem **sayfalanmış queryset** üzerinde yapıldığı için sadece o sayfadaki sınavlar güncellenir; diğer sayfalardaki sınavların `is_active`’i bir sonraki listelemede güncellenir. Büyük ölçekte cron/periodic task ile toplu güncelleme düşünülebilir; mevcut mantık işlevsel.

### 3.5 Yoklama — N+1

**Dosya:** `courses/views.py` — `course_attendance`

- Her öğrenci için her tarih için `Attendance.objects.get(...)` ile tek tek sorgu var; tarih ve öğrenci sayısı artınca **N+1** artar.
- **Öneri:** Önce tüm `Attendance` kayıtlarını `filter(course=course)` ile çekip (values_list veya dict), sonra Python’da (student_id, date) ile eşleştirmek.

### 3.6 Profil tamamlanınca otomatik ders kaydı

**Dosya:** `accounts/views.py` — `profile` (POST)

- Öğrenci profilinde faculty/department/grade tamamlanınca, bu üçüne uyan **tüm** derslere `get_or_create(..., defaults={'status': Enrollment.Status.APPROVED})` ile kayıt yapılıyor.
- Çok sayıda ders varsa tek istekte çok sayıda kayıt oluşur; performans ve istenen iş kuralı (ör. sadece belirli dönem) gözden geçirilebilir.

---

## 4. Veri ve Dosya

### 4.1 Medya dosyası — dosya kapatma

**Dosya:** `ozal_online/views.py` — `media_file`

- DB’de yoksa disk fallback’te `FileResponse(open(full_path, "rb"), ...)` kullanılıyor. Dosya handle response’a veriliyor; Django’nun kapatıp kapatmadığı sürüme bağlı. Yoğun trafikte açık kalan handle riski için `with open(...) as f` ile okuyup `BytesIO` ile cevap vermek daha güvenli.

### 4.2 ExamResult — completed_at

**Dosya:** `courses/models.py` — `ExamResult`

- `completed_at` alanı var; `take_exam` içinde `ExamResult.objects.create(...)` ile **set edilmiyor**. Sonuç kaydı oluşturulurken tamamlanma zamanı yazılmıyor.
- **Öneri:** `completed_at=timezone.now()` eklenebilir; raporlama ve “ne zaman bitirdi” bilgisi için faydalı.

---

## 5. Kod Kalitesi ve Bakım

### 5.1 Bare except ve genel except

- **ozal_online/settings.py:** `except:` (yukarıda belirtildi).
- **courses/google_calendar_api.py:** `get_credentials_path`, `get_token_path`, `get_google_credentials` içinde `except:` kullanılıyor. Hata türü bilinmediği için debug zorlaşır; en azından `except Exception:` ve log önerilir.

### 5.2 Audit log — regex

**Dosya:** `ozal_online/middleware.py` — `AuditLogMiddleware`

- `self._admin_change_re = re.compile(r"^/admin/[^/]+/[^/]+/(add/|\\d+/(change|delete)/)")` — raw string’te `\\d+` tek `\d+` (rakam) anlamına gelir; eşleşme doğru. Add/change/delete path’leri yakalanıyor.

### 5.3 Admin panel yönlendirme

**Dosya:** `ozal_online/middleware.py` — `AdminOnlyLoginMiddleware`

- `/admin/login` → `/yonetim/giris/`, staff için `/admin` → `/yonetim/`. `/admin/logout` ve `/admin/api/` serbest bırakılmış. Mantık tutarlı.

---

## 6. Özet Tablo

| Konu | Konum | Önem | Özet |
|------|--------|------|------|
| Şifre sıfırlama — kayıtsız email | accounts/views.py | Yüksek | `User.objects.get(email=...)` → DoesNotExist → 500; try/except veya get yerine first() |
| E-posta / şifre settings’te | ozal_online/settings.py | Yüksek | Bare except + sabit şifre; env + Exception |
| 515546 özel kodu | accounts/views.py | Orta | Kayıt ve şifre sıfırlamada; prod’da kapatılmalı |
| Rate limit sıfırlanmıyor | ozal_online/middleware.py | Orta | Başarılı girişte cache key silinmeli |
| Misafir materyal erişimi | courses/views.py view_material | Orta | Kural netleştirilmeli (bölüm zorunlu mu?) |
| Yoklama N+1 | courses/views.py course_attendance | Orta | Toplu sorgu + bellek içi eşleştirme |
| ExamResult.completed_at | courses/views.py, models | Düşük | create’te set edilmiyor |
| Medya dosya handle | ozal_online/views.py media_file | Düşük | with open + BytesIO önerilir |
| Bare except | settings, google_calendar_api | Düşük | except Exception + log |

---

## 7. Olumlu Noktalar

- Rol tabanlı erişim (teacher/student/guest) view’larda tutarlı kullanılıyor.
- Ders başlatma/bitirme ve Meet linki (placeholder vs gerçek event) ayrımı yapılmış.
- OAuth state ve redirect_uri session’da saklanıyor; dev ortamında state esnekliği düşünülmüş.
- Session ve CSRF ayarları (HttpOnly, secure, USE_SESSIONS) güvenlik için uygun.
- SiteSettings singleton ve context_processors ile template’lere taşınıyor; hata durumunda varsayılan değerler var.
- Sınav: enrollment, tarih aralığı ve tekrar çözüm engeli kontrol ediliyor.

Bu rapor yalnızca inceleme amaçlıdır; kodda değişiklik yapılmamıştır.
