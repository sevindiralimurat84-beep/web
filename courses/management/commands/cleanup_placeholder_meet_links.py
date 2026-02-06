import re

from django.core.management.base import BaseCommand

from courses.models import Course


class Command(BaseCommand):
    help = "Placeholder (sahte) meet.google.com kodlarını temizler (meet_link=NULL yapar)."

    def handle(self, *args, **options):
        pattern = re.compile(r"^https?://meet\.google\.com/[a-z]{3}-[a-z]{4}-[a-z]{3}/?$")
        qs = Course.objects.filter(meet_link__isnull=False).only("id", "meet_link", "google_event_id")
        total = qs.count()
        cleared = 0

        for c in qs.iterator():
            if c.google_event_id:
                continue
            if c.meet_link and pattern.match(c.meet_link.strip()):
                Course.objects.filter(id=c.id).update(meet_link=None)
                cleared += 1

        self.stdout.write(self.style.SUCCESS(f"OK: {cleared}/{total} course placeholder meet_link temizlendi."))

