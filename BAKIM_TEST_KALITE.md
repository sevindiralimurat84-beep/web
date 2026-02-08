# Bakım, Test ve Kalite Kontrolü

Bu dosya projenin test çalıştırma, bağımlılık yönetimi ve isteğe bağlı kod kalitesi (linter/format) adımlarını özetler. Veri kaybı olmadan ve genel yapıyı bozmadan kullanılabilir.

---

## 1. Testler

### Çalıştırma

```bash
# Tüm testler
python manage.py test

# Sadece accounts ve courses
python manage.py test accounts courses

# Verbose
python manage.py test accounts courses --verbosity=2
```

### Kapsam

- **accounts/tests.py:** Giriş sayfası (GET/POST), kayıt, şifre sıfırlama sayfası, panel yetkisi (staff olmayan panel dashboard'a erişemez), `set_superadmin` ve `setup_admin_accounts` management command'ları.
- **courses/tests.py:** Derslerim ve sınav listesi (giriş gerekir), öğretmen paneli (sadece öğretmen), onaylı kayıt ile dersin listede görünmesi.

### Gereksinim

Testler çalışırken `Pillow` kurulu olmalıdır (sınav sorusu görseli için). Ana bağımlılıklar `requirements.txt` içinde; kurulum: `pip install -r requirements.txt`.

---

## 2. Bağımlılıklar (Requirements Sabitleme)

- **requirements.txt:** Ana proje bağımlılıkları versiyonlu (Django, DRF, crispy-forms, Pillow vb.). Farklı ortamlarda aynı kurulum için:  
  `pip install -r requirements.txt`
- **requirements-mtu.txt:** MTÜ müfredat komutu için ek paketler (requests, beautifulsoup4), versiyonlu. Tam kurulum:  
  `pip install -r requirements.txt -r requirements-mtu.txt`

Versiyonlar değiştirilmeden güncellenirse ortamlar arasında tutarlılık korunur.

---

## 3. Ortam Değişkenleri (.env)

- **.env.example** proje kökündedir; SECRET_KEY, DEBUG, ALLOWED_HOSTS, e-posta ve Redis URL örnekleri içerir.
- Yeni ortam için: `.env.example` dosyasını `.env` olarak kopyalayıp değerleri doldurun. `.env` dosyası Git'e eklenmemelidir.

---

## 4. Linter / Format (İsteğe Bağlı)

Kritik uygulamalarda tutarlı stil için isteğe bağlı olarak kullanılabilir:

- **black:** Kod formatı  
  `pip install black`  
  `black accounts courses ozal_online --exclude migrations`
- **flake8:** Stil ve basit hatalar  
  `pip install flake8`  
  `flake8 accounts courses ozal_online --exclude=migrations --max-line-length=120`

CI kullanıyorsanız bu komutları CI adımına ekleyebilirsiniz. Zorunlu değildir; projede şu an CI tanımlı değilse sadece yerel kontroller için kullanılabilir.

---

## 5. Özet

| Konu | Dosya / Komut |
|------|----------------|
| Testler | `python manage.py test accounts courses` |
| Ana bağımlılıklar | `requirements.txt` (pin'li) |
| MTÜ ek paketleri | `requirements-mtu.txt` (pin'li) |
| Ortam örneği | `.env.example` → `.env` kopyala |
| Linter/format | İsteğe bağlı: black, flake8 |

Bu adımlar genel yapıyı ve veriyi bozmadan uygulanabilir.
