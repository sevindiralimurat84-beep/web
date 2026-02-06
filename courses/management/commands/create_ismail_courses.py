from django.core.management.base import BaseCommand
from accounts.models import User
from courses.models import Course
from datetime import date, timedelta


class Command(BaseCommand):
    help = 'İsmail akademisyeni ve derslerini oluşturur'

    def handle(self, *args, **options):
        # Akademisyeni oluştur veya getir
        email = 'ismail45@gmail.com'
        teacher, created = User.objects.get_or_create(
            email=email,
            defaults={
                'first_name': 'İsmail',
                'last_name': 'Hoca',
                'role': User.Roles.TEACHER,
                'is_active': True,
            }
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS(f'Akademisyen oluşturuldu: {teacher.get_full_name()} ({email})'))
        else:
            self.stdout.write(self.style.WARNING(f'Akademisyen zaten mevcut: {teacher.get_full_name()} ({email})'))
        
        # Yazılım Mühendisliği 1. Sınıf için 10 ders
        software_engineering_courses = [
            'Programlama Temelleri',
            'Veri Yapıları ve Algoritmalar',
            'Nesne Yönelimli Programlama',
            'Veritabanı Yönetim Sistemleri',
            'Web Programlama',
            'Yazılım Mühendisliği',
            'Bilgisayar Ağları',
            'İşletim Sistemleri',
            'Yapay Zeka ve Makine Öğrenmesi',
            'Mobil Uygulama Geliştirme',
        ]
        
        created_count = 0
        for course_name in software_engineering_courses:
            course, created = Course.objects.get_or_create(
                name=course_name,
                teacher=teacher,
                defaults={
                    'allowed_faculty': Course.Faculty.ENGINEERING,
                    'allowed_department': 'Yazılım Mühendisliği',
                    'allowed_grade': 1,
                    'schedule': 'Pazartesi 10:00-12:00',
                    'course_date': date.today() + timedelta(days=created_count),
                }
            )
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f'  - {course_name} oluşturuldu'))
        
        self.stdout.write(self.style.SUCCESS(f'\nYazılım Mühendisliği 1. Sınıf için {created_count} ders oluşturuldu'))
        
        # Farklı bölüm ve sınıflar için 5 ders
        other_courses = [
            {
                'name': 'Genel Kimya',
                'faculty': Course.Faculty.ENGINEERING,
                'department': 'Kimya Mühendisliği',
                'grade': 1,
            },
            {
                'name': 'İleri Matematik',
                'faculty': Course.Faculty.ENGINEERING,
                'department': 'Endüstri Mühendisliği',
                'grade': 2,
            },
            {
                'name': 'Anatomi ve Fizyoloji',
                'faculty': Course.Faculty.HEALTH,
                'department': 'Hemşirelik',
                'grade': 1,
            },
            {
                'name': 'Türk Dili ve Edebiyatı',
                'faculty': Course.Faculty.SOCIAL,
                'department': 'Türk Dili ve Edebiyatı',
                'grade': 3,
            },
            {
                'name': 'Temel Tasarım İlkeleri',
                'faculty': Course.Faculty.ART,
                'department': 'Grafik Tasarım',
                'grade': 1,
            },
        ]
        
        created_count_other = 0
        for course_data in other_courses:
            course, created = Course.objects.get_or_create(
                name=course_data['name'],
                teacher=teacher,
                defaults={
                    'allowed_faculty': course_data['faculty'],
                    'allowed_department': course_data['department'],
                    'allowed_grade': course_data['grade'],
                    'schedule': 'Salı 14:00-16:00',
                    'course_date': date.today() + timedelta(days=created_count_other + 10),
                }
            )
            if created:
                created_count_other += 1
                self.stdout.write(self.style.SUCCESS(f'  - {course_data["name"]} ({course_data["department"]} - {course_data["grade"]}. Sınıf) oluşturuldu'))
        
        self.stdout.write(self.style.SUCCESS(f'\nFarklı bölüm ve sınıflar için {created_count_other} ders oluşturuldu'))
        self.stdout.write(self.style.SUCCESS(f'\nToplam: {created_count + created_count_other} ders oluşturuldu'))















