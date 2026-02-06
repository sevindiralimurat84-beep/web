"""
Eski ders materyallerini (diskte MEDIA_ROOT altında olan) veritabanına (DbMediaFile / binary) taşır.
Binary storage'a geçiş sonrası "dosya bulunamadı" hatası alan materyaller için çalıştırın.

Kullanım:
  python manage.py migrate_course_materials_to_db
  python manage.py migrate_course_materials_to_db --dry-run  # Sadece listele, yazma
"""
import os
from django.core.management.base import BaseCommand
from django.conf import settings
from django.utils._os import safe_join
from django.core.files.base import ContentFile

from courses.models import CourseMaterial
from ozal_online.models import DbMediaFile
from ozal_online.db_media_storage import DatabaseMediaStorage


def _normalize_name(name):
    return (name or '').replace('\\', '/').lstrip('/')


class Command(BaseCommand):
    help = "Diskteki ders materyallerini veritabanına (DbMediaFile) taşır."

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Sadece taşınacak dosyaları listele, DB\'ye yazma.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN – DB\'ye yazılmayacak.'))

        media_root = str(settings.MEDIA_ROOT)
        storage = DatabaseMediaStorage()
        migrated = 0
        skipped_db = 0
        skipped_missing = 0
        errors = 0

        for mat in CourseMaterial.objects.filter(file__isnull=False).exclude(file=''):
            name = mat.file.name
            if not name:
                continue

            # Zaten DB'de mi?
            if DbMediaFile.objects.filter(name=_normalize_name(name)).exists():
                skipped_db += 1
                continue

            # Disk üzerinde var mı?
            try:
                full_path = safe_join(media_root, name)
            except Exception:
                self.stdout.write(self.style.ERROR(f'  Güvensiz yol atlandı: {name}'))
                errors += 1
                continue

            if not os.path.isfile(full_path):
                skipped_missing += 1
                self.stdout.write(self.style.WARNING(f'  Disk üzerinde yok: {name}'))
                continue

            if dry_run:
                self.stdout.write(f'  Taşınacak: {name} (CourseMaterial id={mat.id}, {mat.title})')
                migrated += 1
                continue

            try:
                with open(full_path, 'rb') as f:
                    content = f.read()
                storage.save(name, ContentFile(content))
                migrated += 1
                self.stdout.write(self.style.SUCCESS(f'  Taşındı: {name}'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  Hata ({name}): {e}'))
                errors += 1

        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(
                f'Bitti. Taşınan: {migrated}, Zaten DB\'de: {skipped_db}, Disk\'te yok: {skipped_missing}, Hata: {errors}'
            )
        )
