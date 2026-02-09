"""
E-posta gönderimini test etmek için management komutu
Kullanım: python manage.py test_email recipient@example.com
"""
from django.core.management.base import BaseCommand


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
        
        # E-posta ayarlarını kontrol et (SiteSettings kullanılıyor)
        self.stdout.write("\nE-posta Ayarları (Site Ayarları → E-posta):")
        try:
            from ozal_online.models import SiteSettings
            s = SiteSettings.load()
            self.stdout.write(f"  E-posta Aktif: {'Evet' if s.email_enabled else 'Hayır'}")
            self.stdout.write(f"  EMAIL_HOST: {s.email_host or '(boş)'}")
            self.stdout.write(f"  EMAIL_PORT: {s.email_port}")
            self.stdout.write(f"  TLS: {s.email_use_tls}")
            self.stdout.write(f"  EMAIL_HOST_USER: {'✓ Ayarlanmış' if (s.email_host_user or '').strip() else '✗ AYARLANMAMIŞ'}")
            self.stdout.write(f"  EMAIL_HOST_PASSWORD: {'✓ Ayarlanmış' if s.email_host_password else '✗ AYARLANMAMIŞ'}")
            self.stdout.write(f"  Gönderen (from): {s.email_from or s.email_host_user or '(boş)'}")
            if not s.email_enabled or not (s.email_host_user or '').strip() or not s.email_host_password:
                self.stdout.write(self.style.ERROR("\n⚠️  E-posta ayarları eksik!"))
                self.stdout.write("Yönetim paneli → Site Ayarları → E-posta: 'E-posta Aktif' işaretleyin ve SMTP bilgilerini girin.")
                return
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  Site ayarları yüklenemedi: {e}"))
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
            
            from ozal_online.mail_backend import send_site_mail
            send_site_mail(
                subject,
                message,
                None,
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











