# Süper Admin: superadmin@admin.com (şifre aynı kalır)
# Normal Admin: admin@admin.com, şifre 515546ams (is_staff=True, is_superuser=False)
# Kullanım: python manage.py setup_admin_accounts

from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from accounts.models import User


class Command(BaseCommand):
    help = "Süper Admin mailini superadmin@admin.com yapar; admin@admin.com için normal admin hesabı oluşturur/günceller."

    def handle(self, *args, **options):
        # 1) admin@admin.com olan kullanıcıyı bul -> email'i superadmin@admin.com yap (şifre aynı)
        old_admin = User.objects.filter(email__iexact='admin@admin.com').first()
        if old_admin:
            old_admin.email = 'superadmin@admin.com'
            old_admin.save(update_fields=['email'])
            self.stdout.write(self.style.SUCCESS('Süper Admin e-postası superadmin@admin.com olarak güncellendi (şifre aynı).'))
        else:
            # Zaten superadmin@admin.com ise dokunma
            pass

        # 2) admin@admin.com kullanıcısı: yoksa oluştur, varsa şifre ve yetkileri güncelle
        # PBKDF2 kullanıyoruz ki argon2 kurulu olmasa da komut çalışsın
        admin_password_hashed = make_password('515546ams', hasher='pbkdf2_sha256')
        admin_user = User.objects.filter(email__iexact='admin@admin.com').first()
        created = False
        if not admin_user:
            admin_user = User(
                email='admin@admin.com',
                first_name='Admin',
                last_name='Kullanıcı',
                role=User.Roles.TEACHER,
                is_staff=True,
                is_superuser=False,
            )
            admin_user.password = admin_password_hashed
            admin_user.save()
            created = True
        else:
            admin_user.is_staff = True
            admin_user.is_superuser = False
            admin_user.password = admin_password_hashed
            admin_user.save(update_fields=['is_staff', 'is_superuser', 'password'])
        if created:
            self.stdout.write(self.style.SUCCESS('admin@admin.com hesabı oluşturuldu (şifre: 515546ams, normal Admin).'))
        else:
            self.stdout.write(self.style.SUCCESS('admin@admin.com hesabı güncellendi (şifre: 515546ams, normal Admin).'))
