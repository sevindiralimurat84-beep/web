"""
Süresi dolmuş veya kullanılmış doğrulama kodlarını siler.
DB şişmesini önlemek için cron/celery ile düzenli çalıştırın (örn. günde bir).
"""
from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from accounts.models import PasswordResetCode, LoginCode, RegisterCode


class Command(BaseCommand):
    help = 'Süresi dolmuş veya kullanılmış şifre sıfırlama, giriş ve kayıt kodlarını siler.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Silmeyi gerçekleştirme, sadece silinecek kayıt sayılarını göster.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        now = timezone.now()
        q = Q(expires_at__lt=now) | Q(is_used=True)

        deleted_pr = PasswordResetCode.objects.filter(q).count()
        if not dry_run:
            PasswordResetCode.objects.filter(q).delete()

        deleted_lc = LoginCode.objects.filter(q).count()
        if not dry_run:
            LoginCode.objects.filter(q).delete()

        deleted_rc = RegisterCode.objects.filter(q).count()
        if not dry_run:
            RegisterCode.objects.filter(q).delete()

        self.stdout.write(
            self.style.SUCCESS(
                f'Şifre sıfırlama: {deleted_pr}, Giriş: {deleted_lc}, Kayıt: {deleted_rc} kayıt '
                + ('(dry-run, silinmedi)' if dry_run else 'silindi.')
            )
        )
