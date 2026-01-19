# Tarayıcı HTTPS Hatası Düzeltme Rehberi

## Sorun Devam Ediyorsa

Eğer hala "You're accessing the development server over HTTPS" hatası görüyorsanız, tarayıcı önbelleğini temizlemeniz gerekiyor.

## Hızlı Çözüm

### 1. Tarayıcı Önbelleğini Temizle

#### Chrome/Edge:
1. `Ctrl + Shift + Delete` tuşlarına basın
2. "Cached images and files" seçeneğini işaretleyin
3. "Clear data" butonuna tıklayın

**VEYA**

1. Adres çubuğuna şunu yazın: `chrome://net-internals/#hsts`
2. "Delete domain security policies" bölümüne `127.0.0.1` yazın
3. "Delete" butonuna tıklayın

#### Firefox:
1. `Ctrl + Shift + Delete` tuşlarına basın
2. "Cache" seçeneğini işaretleyin
3. "Clear Now" butonuna tıklayın

### 2. Gizli/Özel Modda Deneyin

Tarayıcıyı gizli/özel modda açın ve şu adresi deneyin:
```
http://127.0.0.1:8000
```

### 3. Farklı Tarayıcı Deneyin

Eğer Chrome kullanıyorsanız Firefox, Firefox kullanıyorsanız Chrome deneyin.

### 4. Sunucuyu Yeniden Başlatın

Terminal'de:
1. `Ctrl + C` ile sunucuyu durdurun
2. Tekrar başlatın: `python manage.py runserver`

### 5. Doğru URL Kullanın

**KESINLIKLE HTTP KULLANIN:**
```
http://127.0.0.1:8000  ✅ DOĞRU
```

**ASLA HTTPS KULLANMAYIN:**
```
https://127.0.0.1:8000  ❌ YANLIŞ
```

## Ayarlar Kontrol Edildi

✅ `DEBUG = True` (development modu)
✅ `SECURE_SSL_REDIRECT = False` (development'ta kapalı)
✅ `SESSION_COOKIE_SECURE = False` (development'ta kapalı)

## Hala Çalışmıyorsa

1. Tarayıcıyı tamamen kapatıp yeniden açın
2. Bilgisayarı yeniden başlatın (son çare)
3. Farklı bir port kullanın:
   ```bash
   python manage.py runserver 8001
   ```
   Sonra: `http://127.0.0.1:8001`

## Not

Bu hatalar sadece development'ta görünür ve normaldir. Production'da HTTPS kullanılacağı için bu sorun olmayacak.




















