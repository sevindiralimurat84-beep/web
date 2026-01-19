from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.models import StudentProfile
import random

User = get_user_model()

# Bölüm tanımları
DEPARTMENTS = {
    'ENG': [
        'Yazılım Mühendisliği',
        'Bilgisayar Mühendisliği',
        'Elektrik-Elektronik Mühendisliği',
        'İnşaat Mühendisliği',
        'Makine Mühendisliği',
    ],
    'ECO': [
        'İşletme',
        'İktisat',
        'Siyaset Bilimi ve Kamu Yönetimi',
        'Uluslararası Ticaret ve Lojistik',
        'Yönetim Bilişim Sistemleri',
    ],
    'HLT': [
        'Hemşirelik',
        'Fizyoterapi ve Rehabilitasyon',
        'Beslenme ve Diyetetik',
        'Sağlık Yönetimi',
    ],
}

# Sahte isimler
FIRST_NAMES = [
    'Ahmet', 'Mehmet', 'Ali', 'Mustafa', 'Hasan', 'Hüseyin', 'İbrahim', 'Osman',
    'Fatma', 'Ayşe', 'Zeynep', 'Elif', 'Merve', 'Selin', 'Büşra', 'Derya',
    'Emre', 'Can', 'Burak', 'Kerem', 'Eren', 'Arda', 'Kaan', 'Deniz',
    'Selin', 'Ceren', 'Gizem', 'Burcu', 'Pınar', 'Özge', 'Seda', 'Aslı'
]

LAST_NAMES = [
    'Yılmaz', 'Kaya', 'Demir', 'Şahin', 'Çelik', 'Yıldız', 'Yıldırım', 'Öztürk',
    'Aydın', 'Özdemir', 'Arslan', 'Doğan', 'Kılıç', 'Aslan', 'Çetin', 'Kara',
    'Koç', 'Polat', 'Özkan', 'Kurt', 'Şimşek', 'Erdoğan', 'Güneş', 'Bozkurt',
    'Türk', 'Akar', 'Ateş', 'Bulut', 'Çakır', 'Duran', 'Ertürk', 'Güler'
]


class Command(BaseCommand):
    help = 'Tüm profilleri sil ve test verileri oluştur'

    def add_arguments(self, parser):
        parser.add_argument(
            '--password',
            type=str,
            default='515546ams',
            help='Öğrenci ve akademisyen şifreleri (varsayılan: 515546ams)',
        )

    def handle(self, *args, **options):
        password = options['password']
        
        self.stdout.write(self.style.WARNING('Tüm kullanıcılar siliniyor (superuser hariç)...'))
        
        # Superuser'ları koru, diğer tüm kullanıcıları sil
        superusers = User.objects.filter(is_superuser=True)
        superuser_emails = list(superusers.values_list('email', flat=True))
        
        # Tüm kullanıcıları sil (superuser hariç)
        deleted_count = User.objects.exclude(is_superuser=True).delete()[0]
        self.stdout.write(self.style.SUCCESS(f'{deleted_count} kullanıcı silindi.'))
        
        # Öğrenci oluştur
        student_count = 0
        for faculty_code, departments in DEPARTMENTS.items():
            for department in departments:
                for grade in [1, 2, 3, 4]:
                    for i in range(10):
                        first_name = random.choice(FIRST_NAMES)
                        last_name = random.choice(LAST_NAMES)
                        email = f"{first_name.lower()}.{last_name.lower()}.{department.lower().replace(' ', '').replace('-', '')}.{grade}.{i+1}@test.edu.tr"
                        
                        # Email benzersiz olmalı, eğer varsa numara ekle
                        counter = 1
                        original_email = email
                        while User.objects.filter(email=email).exists():
                            email = f"{original_email.split('@')[0]}{counter}@test.edu.tr"
                            counter += 1
                        
                        user = User.objects.create_user(
                            email=email,
                            password=password,
                            first_name=first_name,
                            last_name=last_name,
                            role=User.Roles.STUDENT
                        )
                        
                        StudentProfile.objects.create(
                            user=user,
                            faculty=faculty_code,
                            department=department,
                            grade=grade
                        )
                        student_count += 1
        
        self.stdout.write(self.style.SUCCESS(f'{student_count} öğrenci oluşturuldu.'))
        
        # Akademisyen oluştur
        teacher_first_name = random.choice(FIRST_NAMES)
        teacher_last_name = random.choice(LAST_NAMES)
        teacher_email = f"{teacher_first_name.lower()}.{teacher_last_name.lower()}.akademisyen@test.edu.tr"
        
        # Email benzersiz olmalı
        counter = 1
        original_teacher_email = teacher_email
        while User.objects.filter(email=teacher_email).exists():
            teacher_email = f"{original_teacher_email.split('@')[0]}{counter}@test.edu.tr"
            counter += 1
        
        teacher = User.objects.create_user(
            email=teacher_email,
            password=password,
            first_name=teacher_first_name,
            last_name=teacher_last_name,
            role=User.Roles.TEACHER
        )
        
        self.stdout.write(self.style.SUCCESS(f'Akademisyen oluşturuldu: {teacher.get_full_name()} ({teacher_email})'))
        self.stdout.write(self.style.SUCCESS(f'\nTüm kullanıcılar için şifre: {password}'))
        self.stdout.write(self.style.SUCCESS(f'\nToplam: {student_count} öğrenci + 1 akademisyen = {student_count + 1} kullanıcı'))















