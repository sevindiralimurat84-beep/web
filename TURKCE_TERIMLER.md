# Türkçe Mesaj ve Terim Tutarlılığı

Projede kullanıcıya dönük tüm mesajlar ve terimler Türkçe sözlük kullanımına uygun tutulmuştur. Veri kaybı olmadan yapılan düzenlemelerin özeti aşağıdadır.

---

## Yapılan Düzenlemeler

### Şablonlar (aria-label, başlık, placeholder)

| Önceki | Sonraki |
|--------|---------|
| `aria-label="Toggle navigation"` | `aria-label="Menüyü aç veya kapat"` |
| `aria-label="Close"` | `aria-label="Kapat"` |
| Sayfa başlığı "Error:" | "Hata:" |
| "Dashboard" (breadcrumb ve h1) | "Kontrol Paneli" |
| "E-mail adresinizi giriniz" | "E-posta adresinizi giriniz" |
| "Akademisyen Email" (toplu ders formatı) | "Akademisyen E-posta" |

### Google / Yetkilendirme mesajları (ozal_online/views.py)

| Önceki | Sonraki |
|--------|---------|
| "Google OAuth Redirect URI boş olamaz." | "Google yetkilendirme yönlendirme adresi (Redirect URI) boş olamaz." |
| "Credentials dosyası bulunamadı" | "Kimlik bilgisi dosyası bulunamadı" |
| "OAuth state bulunamadı" | "Yetkilendirme durumu bulunamadı" |
| "OAuth state uyuşmadı" | "Yetkilendirme durumu uyuşmuyor" |
| "OAuth callback'te 'code' parametresi yok" | "Yetkilendirme geri dönüşünde 'code' parametresi yok" |
| "Google OAuth bağlantısı tamamlandı. Token kaydedildi." | "Google bağlantısı tamamlandı. Erişim bilgisi kaydedildi." |
| "OAuth callback hatası" | "Yetkilendirme geri dönüş hatası" |

### Zaten Türkçe Olanlar

- Tüm `messages.success`, `messages.error`, `messages.info`, `messages.warning` metinleri (accounts, courses, panel) Türkçe.
- Form etiketleri ve placeholder’lar (e-posta, şifre, ders kodu, ara, kaydet, iptal, sil, düzenle vb.) Türkçe.
- Sayfalama: Önceki, Sonraki, İlk, Son.
- Panel: Kaydet, Temizle, Kontrol Paneli, Akademisyen, Öğrenci, Onaylı Kayıt, Toplam Ders vb.

---

## Terim Sözlüğü (Tutarlı Kullanım)

| Terim | Kullanım |
|-------|----------|
| E-posta | "E-mail" yerine (placeholder, etiket, metin) |
| Kimlik bilgisi dosyası | Google credentials dosyası için kullanıcı mesajlarında |
| Yetkilendirme | OAuth bağlamında kullanıcıya gösterilen mesajlarda |
| Erişim bilgisi | Token için kullanıcı mesajlarında |
| Kontrol Paneli | Yönetim paneli ana sayfa başlığı ve breadcrumb |
| Kapat | Modal/alert kapatma butonu aria-label |
| Menüyü aç veya kapat | Navbar toggler aria-label |
| Hata: | Sayfa başlığında hata durumu |

---

## Dil Ayarı

- `LANGUAGE_CODE = 'tr-tr'` (ozal_online/settings/base.py) ile Django varsayılan form hata mesajları Türkçe dil dosyasına göre verilir.

Yeni eklenen kullanıcı mesajlarında bu terimlere ve Türkçe yazım kurallarına uyulması önerilir.
