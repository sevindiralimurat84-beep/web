# Kullanıcı Deneyimi (UX) ve Erişilebilirlik

Bu dosya Bölüm 6 (ONERI_LISTESI.md) kapsamında yapılan iyileştirmeleri özetler. Veri kaybı olmadan ve genel yapıyı bozmadan uygulanmıştır.

---

## 6.1 Form hata mesajları

- **Alan bazlı hatalar:** Giriş ve kayıt şablonlarında her alanın altında `form.<alan>.errors` gösteriliyor; böylece hangi alanda hata olduğu net.
- **Genel uyarı:** Login’de “Lütfen aşağıdaki hatayı/hataları düzeltin” metni kullanılıyor.
- **Ortak partial:** `templates/partials/form_field_errors.html` — genel form hata kutusu ve `non_field_errors` listesi. Yeni formlarda `{% include 'partials/form_field_errors.html' %}` ile kullanılabilir.

---

## 6.2 Mobil uyumluluk

- **Viewport:** `templates/base.html` ve `templates/yonetim/base.html` içinde `<meta name="viewport" content="width=device-width, initial-scale=1">` tanımlı.
- **Panel:** 992px altında sidebar sola gizleniyor; hamburger butonu (Menüyü aç/kapat) ile açılıyor. Overlay ile kapatma mevcut.
- **Login:** `accounts/login.html` içinde `@media (max-width: 768px)` ve `575.98px` ile padding ve font boyutları mobil için ayarlı.

---

## 6.3 Erişilebilirlik (a11y)

- **Label–input eşleşmesi:** Formlarda `for="{{ form.alan.id_for_label }}"` ve `id="{{ form.alan.id_for_label }}"` kullanılıyor (login, register, bulk form).
- **Aria-label:**  
  - Giriş: “Giriş yap butonu”, “Şifreyi göster veya gizle”.  
  - Sınav: “Sınavı bitir ve gönder”, “Sınavı gönder”.  
  - Toplu ders: “Toplu ders yükleme gönder”.  
  - Panel: “Menüyü aç/kapat”, görsel büyütme modalında “Kapat”.
- **Role/status:** Loading spinner’larda `role="status"` ve `aria-hidden="true"` kullanıldı.

---

## 6.4 Dil ve çeviri

- **Şablon:** `base.html` içinde `{% load i18n %}` ve varsayılan sayfa başlığı `{% translate "MTÜ Online Eğitim" %}` ile işaretlendi.
- **Login:** `accounts/login.html` zaten `{% load i18n %}` ve `{% translate %}`, `{% blocktranslate %}` kullanıyor.
- **Genişletme:** Yeni sabit metinlerde `{% translate "metin" %}` veya modellerde `gettext_lazy` kullanılarak ileride çoklu dil eklenebilir.

---

## 6.5 Loading / çift tıklama önleme

- **Sınav (take_exam):** “Evet, Bitir” ve “Tamam” (ihlal modalı) tıklandığında butonlar devre dışı bırakılıyor ve “Gönderiliyor...” + spinner gösteriliyor; `submitExamNow()` tekrar çağrılsa da form yalnızca bir kez gönderiliyor.
- **Toplu ders (bulk_course_create):** Form gönderilirken submit butonu devre dışı bırakılıyor, metin “Yükleniyor...” oluyor ve spinner ekleniyor; çift tıklama ile iki kez gönderim engelleniyor.

---

## Özet

| Madde | Uygulama |
|-------|----------|
| 6.1 Form hataları | Alan bazlı hata gösterimi + `partials/form_field_errors.html` |
| 6.2 Mobil | Viewport + panel responsive sidebar + login mobil stilleri |
| 6.3 Erişilebilirlik | label-for, aria-label, role="status" |
| 6.4 Çeviri | i18n yüklü, base title ve login’de translate örnekleri |
| 6.5 Loading | Sınav ve toplu ders formunda buton disable + “Yükleniyor/Gönderiliyor” |

Bu düzenlemeler mevcut işlevleri ve veriyi koruyacak şekilde yapılmıştır.
