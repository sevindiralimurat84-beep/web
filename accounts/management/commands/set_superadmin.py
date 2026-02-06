# Yönetim paneli RBAC: Mevcut admin kullanıcıyı Süper Admin yapmak için
# Kullanım: python manage.py set_superadmin
#   veya:  python manage.py set_superadmin --email=admin@example.com

from django.core.management.base import BaseCommand
from accounts.models import User


class Command(BaseCommand):
    help = "Belirtilen veya ilk staff kullanıcıyı Süper Admin (is_superuser=True) yapar."

    def add_arguments(self, parser):
        parser.add_argument(
            '--email',
            type=str,
            help='Süper Admin yapılacak kullanıcının e-posta adresi. Verilmezse ilk staff kullanıcı seçilir.',
        )

    def handle(self, *args, **options):
        email = options.get('email')
        if email:
            user = User.objects.filter(email__iexact=email).first()
            if not user:
                self.stderr.write(self.style.ERROR(f'E-posta ile kullanıcı bulunamadı: {email}'))
                return
        else:
            user = User.objects.filter(is_staff=True).order_by('pk').first()
            if not user:
                self.stderr.write(self.style.ERROR('Hiç staff kullanıcı yok. Önce is_staff=True olan bir kullanıcı oluşturun.'))
                return
        if user.is_superuser:
            self.stdout.write(self.style.WARNING(f'"{user.email}" zaten Süper Admin.'))
            return
        user.is_superuser = True
        user.save(update_fields=['is_superuser'])
        self.stdout.write(self.style.SUCCESS(f'"{user.email}" kullanıcısı Süper Admin olarak güncellendi.'))
