"""
E-posta gönderimini test etmek için management komutu
Kullanım: python manage.py test_email recipient@example.com
"""
from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string


class Command(BaseCommand):
    help = 'E-posta gönderimini test eder'

    def add_arguments(self, parser):
        parser.add_argument(
            'email',
            type=str,
            help='Test e-postasının gönderileceği e-posta adresi'
        )

    def handle(self, *args, **options):
        recipient_email = options['email']
        
        self.stdout.write("\n" + "="*60)
        self.stdout.write(self.style.SUCCESS("E-POSTA GÖNDERİM TESTİ"))
        self.stdout.write("="*60)
        
        # E-posta ayarlarını kontrol et
        self.stdout.write("\nE-posta Ayarları:")
        self.stdout.write(f"  EMAIL_BACKEND: {settings.EMAIL_BACKEND}")
        self.stdout.write(f"  EMAIL_HOST: {settings.EMAIL_HOST}")
        self.stdout.write(f"  EMAIL_PORT: {settings.EMAIL_PORT}")
        self.stdout.write(f"  EMAIL_USE_TLS: {settings.EMAIL_USE_TLS}")
        self.stdout.write(f"  EMAIL_HOST_USER: {'✓ Ayarlanmış' if settings.EMAIL_HOST_USER else '✗ AYARLANMAMIŞ'}")
        self.stdout.write(f"  EMAIL_HOST_PASSWORD: {'✓ Ayarlanmış' if settings.EMAIL_HOST_PASSWORD else '✗ AYARLANMAMIŞ'}")
        self.stdout.write(f"  DEFAULT_FROM_EMAIL: {settings.DEFAULT_FROM_EMAIL}")
        
        if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
            self.stdout.write(self.style.ERROR("\n⚠️  E-posta ayarları eksik!"))
            self.stdout.write("Lütfen environment variable'ları ayarlayın:")
            self.stdout.write("  PowerShell: $env:EMAIL_HOST_USER='your_email@gmail.com'")
            self.stdout.write("  PowerShell: $env:EMAIL_HOST_PASSWORD='your_app_password'")
            return
        
        # Test e-postası gönder
        self.stdout.write(f"\nTest e-postası gönderiliyor: {recipient_email}")
        
        try:
            subject = 'Malatya Turgut Özal Üniversitesi - Test E-postası'
            message = """
Bu bir test e-postasıdır.

E-posta ayarlarınız başarıyla yapılandırılmıştır.

Uygulama: Online Eğitim Sistemi
Üniversite: Malatya Turgut Özal Üniversitesi
"""
            
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [recipient_email],
                fail_silently=False,
            )
            
            self.stdout.write(self.style.SUCCESS("\n✓ Test e-postası başarıyla gönderildi!"))
            self.stdout.write(f"Lütfen {recipient_email} adresindeki gelen kutunuzu kontrol edin.")
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"\n✗ E-posta gönderim hatası: {str(e)}"))
            self.stdout.write("\nHata Detayları:")
            self.stdout.write(f"  Hata Tipi: {type(e).__name__}")
            self.stdout.write(f"  Hata Mesajı: {str(e)}")
            
            error_msg = str(e).lower()
            if 'authentication' in error_msg or '535' in error_msg:
                self.stdout.write("\nÇözüm:")
                self.stdout.write("  1. Gmail kullanıyorsanız uygulama şifresi oluşturun:")
                self.stdout.write("     https://myaccount.google.com/apppasswords")
                self.stdout.write("  2. E-posta adresini ve şifreyi kontrol edin")
            elif 'connection' in error_msg or 'timeout' in error_msg:
                self.stdout.write("\nÇözüm:")
                self.stdout.write("  1. Internet bağlantınızı kontrol edin")
                self.stdout.write("  2. EMAIL_HOST ayarını kontrol edin")
            elif 'ssl' in error_msg or 'tls' in error_msg:
                self.stdout.write("\nÇözüm:")
                self.stdout.write("  1. EMAIL_USE_TLS ayarını kontrol edin")
                self.stdout.write("  2. EMAIL_PORT ayarını kontrol edin (Gmail için 587)")
        
        self.stdout.write("\n" + "="*60 + "\n")











