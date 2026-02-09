# E-posta Ayarları (Şifre Sıfırlama ve Doğrulama Kodları)

Şifre sıfırlama ve kayıt doğrulama kodları **kendi e-posta sunucunuz / SMTP hesabınız** üzerinden gönderilir. Geliştirme modu veya ekranda kod gösterme yoktur; kullanıcılar kodu yalnızca e-postalarında görür.

**Önemli:** E-posta ayarları her gönderimde **Site Ayarları**ndan okunur. Panelden yaptığınız değişiklikler sunucuyu yeniden başlatmadan uygulanır.

## Ayarlar Nerede Yapılır?

1. **Yönetim paneline** giriş yapın.
2. **Site Ayarları** (veya **Ozal Online** → **Site Settings**) sayfasına gidin.
3. **E-posta** bölümünü açın.

## Yapılacak Ayarlar

| Alan | Açıklama |
|------|----------|
| **E-posta Aktif** | İşaretleyin. Kapalıyken e-postalar gönderilmez (sadece konsola yazılır). |
| **E-posta Sunucusu** | SMTP sunucusu (örn. `smtp.gmail.com`, `smtp.office365.com`) |
| **E-posta Portu** | Genelde `587` (TLS) veya `465` (SSL) |
| **TLS Kullan** | Çoğu sunucu için işaretli |
| **E-posta Kullanıcı Adı** | SMTP giriş e-posta adresiniz |
| **E-posta Şifresi** | SMTP şifresi veya **uygulama şifresi** (Gmail/Google için) |
| **Gönderen E-posta** | Maillerin "Kimden" adresi (genelde kullanıcı adı ile aynı) |

## Gmail Kullanıyorsanız

- Normal hesap şifresi yerine **Uygulama şifresi** kullanın.
- Google Hesabı → Güvenlik → 2 adımlı doğrulama açık olmalı.
- “Uygulama şifreleri” bölümünden yeni şifre oluşturup **E-posta Şifresi** alanına **boşluksuz** yapıştırın (sistem boşlukları siliyor).

**Çalışmıyorsa:** E-posta Sunucusu `smtp.gmail.com`, Port `587`, TLS işaretli; Gönderen = Gmail adresiniz. Hata mesajında "535" veya "authentication" varsa uygulama şifresini yenileyin.

## Test

- Site Ayarları’nda e-postayı aktif edip kaydettikten sonra **Şifremi Unuttum** ile deneyin.
- Doğrulama kodu yalnızca kullanıcının e-posta kutusuna gider; sayfada kod gösterilmez.
- Komut satırından test: `python manage.py test_email alici@example.com` — mevcut Site Ayarları (SMTP) ile test maili gönderir ve ayarları listeler.

## Sorun Giderme

- **E-posta gitmiyorsa:** E-posta Aktif’in işaretli olduğundan, sunucu/port/kullanıcı/şifre bilgilerinin doğru olduğundan emin olun.
- Sunucu loglarında `send_mail` veya SMTP hatalarını kontrol edin.
- Test için: `python manage.py test_email` (projede bu komut varsa) ile SMTP bağlantısını deneyebilirsiniz.
