from django import template
from django.utils import timezone
from datetime import datetime, time
import re

register = template.Library()


def is_course_time_passed(course):
    """
    Ders zamanının geçip geçmediğini kontrol eder.
    Hem Python fonksiyonu hem de Django template filter olarak kullanılabilir.
    Bitirilmiş dersler de zamanı geçmiş gibi davranır.
    
    Args:
        course: Course model instance
        
    Returns:
        bool: Ders zamanı geçmişse veya bitirilmişse True, aksi halde False
    """
    # Bitirilmiş dersler zamanı geçmiş gibi davranır
    if hasattr(course, 'is_finished') and course.is_finished:
        return True
    
    # Ders tarihi yoksa zamanı geçmemiş say
    if not course.course_date:
        return False
    
    # Ders saati yoksa sadece tarih kontrolü yap
    if not course.schedule:
        # Sadece tarih kontrolü - bugünden önceyse geçmiş say
        today = timezone.now().date()
        return course.course_date < today
    
    # Schedule'dan saat bilgisini çıkar
    # Formatlar: "10:00-12:00", "10.00-12.00", "Pazartesi 10:00-12:00" vb. (nokta veya iki nokta üst üste)
    schedule = course.schedule.strip()
    time_pattern = r'(\d{1,2})[.:](\d{2})\s*-\s*(\d{1,2})[.:](\d{2})'
    match = re.search(time_pattern, schedule)
    
    if not match:
        # Saat formatı bulunamazsa sadece tarih kontrolü yap
        today = timezone.now().date()
        return course.course_date < today
    
    # Bitiş saatini al (son saat)
    end_hour = int(match.group(3))
    end_minute = int(match.group(4))
    end_time = time(end_hour, end_minute)
    
    # Ders tarihi ve bitiş saatini birleştir
    course_datetime = timezone.make_aware(
        datetime.combine(course.course_date, end_time)
    )
    
    # Şu anki zamanla karşılaştır
    now = timezone.now()
    
    return now > course_datetime


def is_course_start_time_reached(course):
    """
    Ders başlangıç saatinin gelip gelmediğini kontrol eder.
    "Ders Başlat" butonu sadece bu True olduğunda aktif olmalı.

    Returns:
        bool: Ders tarihi ve başlangıç saati gelmişse True, aksi halde False
    """
    if hasattr(course, 'is_finished') and course.is_finished:
        return False
    if not course.course_date:
        return False
    if not course.schedule:
        return False

    today = timezone.now().date()
    now = timezone.now()

    # Ders tarihi gelecekteyse henüz başlatılamaz
    if course.course_date > today:
        return False

    schedule = course.schedule.strip()
    # Nokta (20.00) ve iki nokta üst üste (20:00) destekle
    time_pattern = r'(\d{1,2})[.:](\d{2})\s*-\s*(\d{1,2})[.:](\d{2})'
    match = re.search(time_pattern, schedule)
    if not match:
        # Saat formatı yoksa başlatma: saat bilinmeden aktif etme
        return False

    start_hour = int(match.group(1))
    start_minute = int(match.group(2))
    start_time = time(start_hour, start_minute)
    course_start_datetime = timezone.make_aware(
        datetime.combine(course.course_date, start_time)
    )
    return now >= course_start_datetime


@register.filter(name='is_course_start_time_reached')
def is_course_start_time_reached_filter(course):
    """Template filter: {{ course|is_course_start_time_reached }}"""
    return is_course_start_time_reached(course)


@register.filter(name='is_course_time_passed')
def is_course_time_passed_filter(course):
    """
    Template filter olarak kullanılmak üzere wrapper fonksiyon.
    Template'lerde: {{ course|is_course_time_passed }}
    """
    return is_course_time_passed(course)


@register.filter(name='weekday_tr')
def weekday_tr(value):
    """
    Tarihi Türkçe gün adına çevirir.
    Template'lerde: {{ course.course_date|weekday_tr }}
    """
    if not value:
        return ''
    
    # Date veya datetime objesi olabilir
    if hasattr(value, 'weekday'):
        weekday = value.weekday()
    elif hasattr(value, 'date'):
        weekday = value.date().weekday()
    else:
        return ''
    
    # Python'da Pazartesi = 0, Pazar = 6
    weekdays_tr = [
        'Pazartesi',
        'Salı',
        'Çarşamba',
        'Perşembe',
        'Cuma',
        'Cumartesi',
        'Pazar'
    ]
    
    if 0 <= weekday <= 6:
        return weekdays_tr[weekday]
    return ''


@register.filter(name='remove_weekday_from_schedule')
def remove_weekday_from_schedule(value):
    """
    Schedule string'inden gün adını kaldırır.
    Örnek: "Pazartesi 10:00-12:00" -> "10:00-12:00"
    Template'lerde: {{ course.schedule|remove_weekday_from_schedule }}
    """
    if not value:
        return ''
    
    value = str(value).strip()
    
    # Türkçe gün adlarını kaldır
    weekdays = [
        'Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 
        'Cuma', 'Cumartesi', 'Pazar',
        'Monday', 'Tuesday', 'Wednesday', 'Thursday',
        'Friday', 'Saturday', 'Sunday'
    ]
    
    for weekday in weekdays:
        # Gün adını ve ardından gelen boşlukları kaldır
        pattern = rf'^{re.escape(weekday)}\s+'
        value = re.sub(pattern, '', value, flags=re.IGNORECASE)
    
    return value.strip()
