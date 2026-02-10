"""
Süresi dolmuş veya kullanılmış doğrulama kodlarını siler.
DB şişmesini önlemek için cron/celery ile düzenli çalıştırın (örn. günde bir).
"""
from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from accounts.models import PasswordResetCode, RegisterCode


class Command(BaseCommand):
    help = 'Süresi dolmuş veya kullanılmış şifre sıfırlama ve kayıt kodlarını siler.'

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

        deleted_rc = RegisterCode.objects.filter(q).count()
        if not dry_run:
            RegisterCode.objects.filter(q).delete()

        self.stdout.write(
            self.style.SUCCESS(
                f'Şifre sıfırlama: {deleted_pr}, Kayıt: {deleted_rc} kayıt '
                + ('(dry-run, silinmedi)' if dry_run else 'silindi.')
            )
        )
