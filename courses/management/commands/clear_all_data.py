"""
Tüm verileri temizleme komutu
Kullanım: python manage.py clear_all_data
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.models import StudentProfile, PasswordResetCode, LoginCode, RegisterCode
from courses.models import Course, Enrollment, Notification, Attendance, CourseMaterial
from django.db import transaction

User = get_user_model()


class Command(BaseCommand):
    help = 'Tüm kullanıcıları, dersleri, bildirimleri ve kodları temizler'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Onay olmadan direkt sil',
        )

    def handle(self, *args, **options):
        force = options['force']
        
        if not force:
            self.stdout.write(self.style.WARNING(
                'UYARI: Bu islem TUM verileri silecektir!'
            ))
            self.stdout.write('Silinecekler:')
            self.stdout.write('  - Tüm kullanıcılar (superuser dahil)')
            self.stdout.write('  - Tüm dersler')
            self.stdout.write('  - Tüm bildirimler')
            self.stdout.write('  - Tüm giriş/şifre sıfırlama/kayıt kodları')
            self.stdout.write('  - Tüm kayıtlar, yoklamalar, materyaller')
            self.stdout.write('')
            
            confirm = input('Devam etmek istediğinizden emin misiniz? (EVET yazın): ')
            if confirm != 'EVET':
                self.stdout.write(self.style.ERROR('İşlem iptal edildi.'))
                return

        self.stdout.write(self.style.WARNING('Veriler temizleniyor...'))
        
        try:
            with transaction.atomic():
                # 1. İlişkili verileri sil (foreign key'ler nedeniyle önce bunları silmeliyiz)
                self.stdout.write('  - Ders materyalleri siliniyor...')
                CourseMaterial.objects.all().delete()
                
                self.stdout.write('  - Yoklamalar siliniyor...')
                Attendance.objects.all().delete()
                
                self.stdout.write('  - Kayıtlar siliniyor...')
                Enrollment.objects.all().delete()
                
                self.stdout.write('  - Bildirimler siliniyor...')
                Notification.objects.all().delete()
                
                self.stdout.write('  - Dersler siliniyor...')
                Course.objects.all().delete()
                
                # 2. Kodları sil
                self.stdout.write('  - Giriş kodları siliniyor...')
                LoginCode.objects.all().delete()
                
                self.stdout.write('  - Şifre sıfırlama kodları siliniyor...')
                PasswordResetCode.objects.all().delete()
                
                self.stdout.write('  - Kayıt kodları siliniyor...')
                RegisterCode.objects.all().delete()
                
                # 3. Profilleri sil
                self.stdout.write('  - Öğrenci profilleri siliniyor...')
                StudentProfile.objects.all().delete()
                
                # 4. Son olarak kullanıcıları sil
                self.stdout.write('  - Kullanıcılar siliniyor...')
                user_count = User.objects.count()
                User.objects.all().delete()
                
                self.stdout.write(self.style.SUCCESS(
                    f'\nBasariliyla tamamlandi!'
                ))
                self.stdout.write(f'  - {user_count} kullanici silindi')
                self.stdout.write('  - Tum dersler silindi')
                self.stdout.write('  - Tum bildirimler silindi')
                self.stdout.write('  - Tum kodlar silindi')
                self.stdout.write('')
                self.stdout.write(self.style.SUCCESS('Veritabani temizlendi!'))
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'\nHata olustu: {str(e)}'))
            raise

