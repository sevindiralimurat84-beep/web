# -*- coding: utf-8 -*-
"""
OBS Bologna (obs.ozal.edu.tr) sitesinden müfredat derslerini çeker ve
CurriculumCourse tablosuna yazar. Veri kaybı olmaz: update_or_create kullanılır.

Kullanım:
  python manage.py sync_obs_curriculum --year 2024-2025
  python manage.py sync_obs_curriculum --year 2024-2025 --faculty ENG --department "Bilgisayar Mühendisliği"
  python manage.py sync_obs_curriculum --dry-run

Önce courses/obs_bologna_urls.py içinde OBS_CURRICULUM_URLS ile her bölüm için
OBS'deki müfredat sayfası URL'sini tanımlayın.
"""
import logging
from django.core.management.base import BaseCommand
from django.db import transaction

logger = logging.getLogger(__name__)

try:
    from courses.management.commands.import_mtu_curriculum import (
        fetch_html,
        parse_yariyil,
        parse_mufredat_table,
        YARIYIL_TO_GRADE_PERIOD,
    )
except ImportError:
    fetch_html = None
    parse_mufredat_table = None
    parse_yariyil = None
    YARIYIL_TO_GRADE_PERIOD = None


class Command(BaseCommand):
    help = "OBS Bologna sitesinden müfredat derslerini çeker (obs_bologna_urls.py'de URL tanımlı olmalı)."

    def add_arguments(self, parser):
        parser.add_argument('--year', default='2024-2025', help='Akademik yıl (örn: 2024-2025)')
        parser.add_argument('--faculty', default=None, help='Sadece bu fakülte kodu (ENG, SOC, ...)')
        parser.add_argument('--department', default=None, help='Sadece bu bölüm adı')
        parser.add_argument('--dry-run', action='store_true', help="Sadece çek, DB'ye yazma")
        parser.add_argument('--insecure', action='store_true', help='SSL doğrulamasını atla')

    def handle(self, *args, **options):
        if not fetch_html or not parse_mufredat_table:
            self.stderr.write('Gerekli: pip install requests beautifulsoup4')
            return

        from courses.models import Semester, CurriculumCourse
        from courses.obs_bologna_urls import OBS_CURRICULUM_URLS

        year = options['year']
        faculty_filter = (options['faculty'] or '').strip() or None
        dept_filter = (options['department'] or '').strip() or None
        dry_run = options['dry_run']
        verify_ssl = not options.get('insecure', False)

        if not OBS_CURRICULUM_URLS:
            self.stdout.write(
                self.style.WARNING(
                    "OBS_CURRICULUM_URLS boş. courses/obs_bologna_urls.py içinde "
                    "(fakülte, bölüm) -> müfredat URL'leri ekleyin."
                )
            )
            return

        stats = {'fetched': 0, 'created': 0, 'updated': 0, 'errors': []}

        for (faculty, department), entries in OBS_CURRICULUM_URLS.items():
            if faculty_filter and faculty != faculty_filter:
                continue
            if dept_filter and department != dept_filter:
                continue
            for entry in entries:
                if entry.get('type') != 'mufredat':
                    continue
                url = entry.get('url')
                if not url:
                    continue
                try:
                    html = fetch_html(url, verify_ssl=verify_ssl)
                    stats['fetched'] += 1
                except Exception as e:
                    stats['errors'].append(f"{url}: {e}")
                    continue

                try:
                    from bs4 import BeautifulSoup
                except ImportError:
                    self.stderr.write('Gerekli: pip install beautifulsoup4')
                    return
                soup = BeautifulSoup(html, 'html.parser')
                rows = parse_mufredat_table(soup, faculty, department)

                if dry_run:
                    self.stdout.write(f"[DRY-RUN] {department}: {len(rows)} ders")
                    continue

                with transaction.atomic():
                    for r in rows:
                        yariyil = r.get('yariyil')
                        if not yariyil:
                            yariyil = 1
                        grade, period = YARIYIL_TO_GRADE_PERIOD.get(yariyil, (1, 'guz'))
                        sem, _ = Semester.objects.get_or_create(
                            academic_year=year,
                            period=period,
                            defaults={'academic_year': year, 'period': period},
                        )
                        obj, created = CurriculumCourse.objects.update_or_create(
                            semester=sem,
                            faculty=faculty,
                            department=department,
                            grade=grade,
                            name=r['name'],
                            defaults={'code': (r.get('code') or '')[:20]},
                        )
                        if created:
                            stats['created'] += 1
                        else:
                            stats['updated'] += 1

        self.stdout.write(
            f"OBS sync: {stats['fetched']} sayfa, {stats['created']} yeni, {stats['updated']} güncellenen ders."
        )
        for e in stats['errors']:
            self.stderr.write(self.style.ERROR(f"Hata: {e}"))
