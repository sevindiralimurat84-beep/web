# HTTPS Hatası Çözümü

## Sorun

Terminal çıktısında şu hatalar görünüyor:
```
Bad request version
You're accessing the development server over HTTPS, but it only supports HTTP
```

## Neden Oluyor?

1. **Tarayıcı HTTPS ile bağlanmaya çalışıyor** ama Django development sunucusu sadece HTTP destekliyor
2. **Güvenlik ayarları** (SECURE_SSL_REDIRECT) development modunda da aktif olabilir
3. **Tarayıcı önbelleği** önceki HTTPS kayıtlarını hatırlıyor olabilir

## Çözüm

### 1. Settings.py Düzeltildi ✅

Development modunda SSL redirect ve secure cookie ayarları devre dışı bırakıldı:

```python
if not DEBUG:
    # Production ayarları
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
else:
    # Development ayarları
    SECURE_SSL_REDIRECT = False
    SESSION_COOKIE_SECURE = False
    CSRF_COOKIE_SECURE = False
```

### 2. Tarayıcı Önbelleğini Temizle

Eğer hala sorun devam ediyorsa:

1. **Chrome/Edge:**
   - `Ctrl + Shift + Delete` → "Cached images and files" seç → Temizle
   - Veya `chrome://net-internals/#hsts` → Domain'i sil

2. **Firefox:**
   - `Ctrl + Shift + Delete` → Önbelleği temizle
   - Veya `about:preferences#privacy` → "Clear Data"

3. **Gizli/Özel Mod:**
   - Tarayıcıyı gizli modda aç ve `http://127.0.0.1:8000` adresini dene

### 3. Doğru URL Kullan

Development sunucusu için **HTTP** kullan:
```
http://127.0.0.1:8000
```

**DEĞİL:**
```
https://127.0.0.1:8000  ❌
```

## Test

1. Sunucuyu yeniden başlat:
   ```bash
   python manage.py runserver
   ```

2. Tarayıcıda şu adresi aç:
   ```
   http://127.0.0.1:8000
   ```

3. Artık hata olmamalı! ✅

## Not

- Development modunda HTTP kullanmak normal ve güvenlidir
- Production'da HTTPS zorunludur ve ayarlar otomatik aktif olacak
- Bu hatalar sadece development'ta görünür, production'da sorun olmaz




















