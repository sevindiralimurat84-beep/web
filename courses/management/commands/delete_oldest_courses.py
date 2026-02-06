from django.core.management.base import BaseCommand
from django.utils import timezone

from courses.models import Course


class Command(BaseCommand):
    help = "Tarihi en eski (en geçmiş) N dersi siler. Varsayılan: 15."

    def add_arguments(self, parser):
        parser.add_argument(
            "count",
            nargs="?",
            type=int,
            default=15,
            help="Silinecek ders sayısı (varsayılan: 15)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Sadece listele, silme.",
        )

    def handle(self, *args, **options):
        count = options["count"]
        dry_run = options["dry_run"]

        # Tarihi olan dersler, en eski tarihten başlayarak
        to_delete = (
            Course.objects.filter(course_date__isnull=False)
            .order_by("course_date")[:count]
        )
        ids = list(to_delete.values_list("id", flat=True))
        courses = list(to_delete)

        if not courses:
            self.stdout.write(self.style.WARNING("Silinecek (tarihi olan) ders bulunamadı."))
            return

        self.stdout.write(f"En geçmiş tarihli {len(courses)} ders:\n")
        for c in courses:
            self.stdout.write(f"  - id={c.id} | {c.course_date} | {c.name} ({c.code})")

        if dry_run:
            self.stdout.write(self.style.WARNING(f"\n[DRY-RUN] {len(courses)} ders silinmedi (--dry-run)."))
            return

        deleted, _ = Course.objects.filter(id__in=ids).delete()
        self.stdout.write(self.style.SUCCESS(f"\n{deleted} ders silindi."))
