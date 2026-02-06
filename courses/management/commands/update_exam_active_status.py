"""
Sınavların is_active alanını start_date/end_date'e göre günceller.
Cron veya periyodik görev ile çalıştırılabilir (örn: her 5 dakikada bir).
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from courses.models import Exam


class Command(BaseCommand):
    help = "Sınavların is_active değerini başlangıç/bitiş tarihine göre günceller."

    def handle(self, *args, **options):
        now = timezone.now()
        activated = Exam.objects.filter(
            start_date__lte=now,
            end_date__gte=now,
            is_active=False,
        ).update(is_active=True)
        deactivated_past = Exam.objects.filter(end_date__lt=now, is_active=True).update(is_active=False)
        deactivated_future = Exam.objects.filter(start_date__gt=now, is_active=True).update(is_active=False)
        self.stdout.write(
            self.style.SUCCESS(
                f"is_active güncellendi: {activated} aktif, {deactivated_past} geçmiş, {deactivated_future} gelecek."
            )
        )
