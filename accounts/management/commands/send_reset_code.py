"""
Şifre sıfırlama kodunu gerçekten gönderir (view ile aynı akış). Test için.
Kullanım: python manage.py send_reset_code kullanici@email.com
"""
from django.core.management.base import BaseCommand
from django.template.loader import render_to_string

from accounts.models import User, PasswordResetCode
from ozal_online.mail_backend import send_site_mail, _get_site_email_config


class Command(BaseCommand):
    help = 'Belirtilen e-postaya şifre sıfırlama doğrulama kodu gönderir (ayarları test eder).'

    def add_arguments(self, parser):
        parser.add_argument('email', type=str, help='Sistemde kayıtlı kullanıcı e-postası')

    def handle(self, *args, **options):
        email = (options['email'] or '').strip()
        if not email:
            self.stdout.write(self.style.ERROR('E-posta adresi gerekli.'))
            return

        self.stdout.write("\n" + "="*60)
        self.stdout.write("ŞİFRE SIFIRLAMA KODU GÖNDERİMİ (test)")
        self.stdout.write("="*60)

        # 1. Ayarları kontrol et
        config = _get_site_email_config()
        if not config:
            self.stdout.write(self.style.ERROR("\nE-posta ayarları yüklü değil. Site Ayarları → E-posta:"))
            self.stdout.write("  - E-posta Aktif işaretli")
            self.stdout.write("  - E-posta Sunucusu: smtp.gmail.com")
            self.stdout.write("  - E-posta Kullanıcı Adı ve E-posta Şifresi (uygulama şifresi) dolu")
            return
        self.stdout.write(f"\n  Gönderen: {config['from_email']}")
        self.stdout.write(f"  SMTP: {config['host']}:{config['port']} (TLS={config['use_tls']}, SSL={config['use_ssl']})")

        # 2. Kullanıcı var mı
        user = User.objects.filter(email__iexact=email).first()
        if not user:
            self.stdout.write(self.style.ERROR(f"\nBu e-posta sistemde kayıtlı değil: {email}"))
            return

        # 3. Kod oluştur
        reset_code = PasswordResetCode.generate_code(user)
        self.stdout.write(f"\n  Oluşturulan kod: {reset_code.code} (1 saat geçerli)")

        # 4. Mail gönder (view ile aynı şablon ve metin)
        subject = 'Şifre Sıfırlama Doğrulama Kodu - Malatya Turgut Özal Üniversitesi'
        html_message = render_to_string('accounts/password_reset_email.html', {
            'user': user,
            'code': reset_code.code,
        })
        plain_message = f"""Sayın {user.get_full_name() or user.email},

Şifre sıfırlama talebiniz alınmıştır. Doğrulama kodunuz:

{reset_code.code}

Bu kod 1 saat geçerlidir. Bu kodu kimseyle paylaşmayın.

İyi günler dileriz.
Malatya Turgut Özal Üniversitesi
"""
        try:
            send_site_mail(
                subject,
                plain_message,
                config['from_email'],
                [user.email],
                html_message=html_message,
                fail_silently=False,
            )
            self.stdout.write(self.style.SUCCESS(f"\n✓ Doğrulama kodu {user.email} adresine gönderildi."))
            self.stdout.write(f"  Kod: {reset_code.code}")
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"\n✗ Gönderim hatası: {e}"))
            self.stdout.write(f"  Tip: {type(e).__name__}")
            import traceback
            self.stdout.write(traceback.format_exc())

        self.stdout.write("\n" + "="*60 + "\n")
