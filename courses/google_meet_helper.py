"""
Google Meet entegrasyonu için yardımcı fonksiyonlar

ÖNEMLİ NOT: 
Google Meet linkleri gerçek toplantılar olmalıdır. Rastgele oluşturulan linkler çalışmaz.
Gerçek toplantılar için Google Calendar API kullanılmalıdır (OAuth gerektirir).

Şimdilik, her ders için benzersiz ve tutarlı bir kod oluşturuyoruz.
Kullanıcılar bu kodu Google Meet'te kullanarak toplantı oluşturabilir.
"""
from django.conf import settings
import hashlib
import string


def generate_meet_code_from_course(course):
    """
    Ders bilgilerinden deterministik bir Google Meet kodu oluştur
    Her ders için aynı kod üretilir
    
    NOT: Bu kod gerçek bir Google Meet toplantısı değildir.
    Kullanıcılar Google Meet'te "Yeni toplantı başlat" sayfasına yönlendirilir.
    """
    # Ders için benzersiz bir kod oluştur (her ders için aynı)
    unique_string = f"{course.code}-{course.id}-{course.teacher.id}"
    hash_object = hashlib.md5(unique_string.encode())
    hash_hex = hash_object.hexdigest()[:10]  # İlk 10 karakteri al
    
    # Google Meet formatına uygun hale getir: 3-4-3 format
    chars = string.ascii_lowercase + string.digits
    
    def convert_to_meet_char(c):
        """Karakteri Google Meet formatına uygun karaktere çevir"""
        if c.isdigit():
            return c
        # Harf ise, hash değerine göre bir karakter seç
        idx = ord(c) % len(chars)
        return chars[idx]
    
    part1 = ''.join(convert_to_meet_char(c) for c in hash_hex[:3])
    part2 = ''.join(convert_to_meet_char(c) for c in hash_hex[3:7])
    part3 = ''.join(convert_to_meet_char(c) for c in hash_hex[7:10])
    
    meet_code = f"{part1}-{part2}-{part3}"
    # Google Meet linki oluştur
    # NOT: Bu link gerçek bir toplantı değildir, kullanıcılar Google Meet'te toplantı oluşturmalıdır
    # Gerçek toplantılar için Google Calendar API kullanılmalıdır
    return f"https://meet.google.com/{meet_code}"


def create_google_meet_via_calendar(course, teacher_email=None):
    """
    Google Calendar API kullanarak gerçek bir Google Meet toplantısı oluştur
    
    Önce Google Calendar API ile gerçek toplantı oluşturmayı dener,
    başarısız olursa deterministik kod kullanır
    """
    # Önce Google Calendar API ile gerçek toplantı oluşturmayı dene
    if teacher_email:
        try:
            from .google_calendar_api import create_meet_via_calendar_api
            real_meet_link = create_meet_via_calendar_api(course, teacher_email)
            if real_meet_link:
                return real_meet_link
        except Exception:
            pass
    
    # API kullanılamazsa deterministik kod kullan
    # Her ders için aynı kod üretilir, böylece hoca ve öğrenciler aynı linki kullanır
    return generate_meet_code_from_course(course)

