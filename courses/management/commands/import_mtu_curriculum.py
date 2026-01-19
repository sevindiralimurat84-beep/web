# -*- coding: utf-8 -*-
"""
MTÜ (Malatya Turgut Özal Üniversitesi) okul sitesinden müfredat ve ders programını çeker.
Kullanım:
  python manage.py import_mtu_curriculum --year 2024-2025
  python manage.py import_mtu_curriculum --year 2024-2025 --faculty ENG --department "Yazılım Mühendisliği"

Gereksinim: pip install requests beautifulsoup4
"""
import re
import logging
from datetime import time
from django.core.management.base import BaseCommand
from django.db import transaction

logger = logging.getLogger(__name__)

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    requests = None
    BeautifulSoup = None


# Yarıyıl (1-8) -> (sınıf, dönem): 1=guz, 2=bahar
# 1. Yarıyıl -> 1. sınıf Güz, 2. Yarıyıl -> 1. sınıf Bahar, ...
YARIYIL_TO_GRADE_PERIOD = {
    1: (1, 'guz'), 2: (1, 'bahar'), 3: (2, 'guz'), 4: (2, 'bahar'),
    5: (3, 'guz'), 6: (3, 'bahar'), 7: (4, 'guz'), 8: (4, 'bahar'),
}


def parse_yariyil(text):
    """Metinden yarıyıl numarası (1-8) çıkar. Örn: '1. Yarıyıl', 'Yarıyıl 1', '1'."""
    if not text:
        return None
    m = re.search(r'(\d)\s*\.?\s*(?:Yarıyıl|yarıyıl)?|Yarıyıl\s*[:.]?\s*(\d)', str(text), re.I)
    if m:
        n = int(m.group(1) or m.group(2))
        if 1 <= n <= 8:
            return n
    m = re.search(r'^(\d)$', str(text).strip())
    if m:
        n = int(m.group(1))
        if 1 <= n <= 8:
            return n
    return None


def fetch_html(url, timeout=15, verify_ssl=True):
    """URL'den HTML içeriği çeker."""
    if not requests:
        raise ImportError("requests kütüphanesi gerekli: pip install requests")
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml',
        'Accept-Language': 'tr-TR,tr;q=0.9,en;q=0.8',
    }
    if not verify_ssl:
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    r = requests.get(url, headers=headers, timeout=timeout, verify=verify_ssl)
    r.raise_for_status()
    r.encoding = r.apparent_encoding or 'utf-8'
    return r.text


def parse_mufredat_table(soup, faculty, department):
    """
    Müfredat sayfasındaki tablolardan ders bilgisi çıkarır.
    Aranan sütunlar (Türkçe): Ders Kodu, Ders Adı, Yarıyıl, Dönem, T, U, L, AKTS, vb.
    Returns: [ {'code': str, 'name': str, 'yariyil': int 1-8} ]
    """
    rows_data = []
    for table in soup.find_all('table'):
        headers = []
        thead = table.find('thead') or table.find('tr')
        if thead:
            for th in (thead.find_all('th') or thead.find_all('td')):
                h = (th.get_text(strip=True) or '').lower()
                headers.append(h)
        # Sütun indekslerini bul
        code_idx = name_idx = yariyil_idx = -1
        for i, h in enumerate(headers):
            if 'kod' in h or 'code' in h:
                code_idx = i
            if 'ders adı' in h or 'adı' in h or 'ad ' in h or 'name' in h or 'ders' == h[:4]:
                name_idx = i
            if 'yarıyıl' in h or 'dönem' in h or 'yariyil' in h or 'sınıf' in h:
                yariyil_idx = i
        if name_idx < 0:
            # Bazen "Ders" tek başına
            for i, h in enumerate(headers):
                if 'ders' in h and 'içerik' not in h:
                    name_idx = i
                    break
        # Tbody satırları
        tbody = table.find('tbody') or table
        for tr in tbody.find_all('tr'):
            cells = tr.find_all(['td', 'th'])
            if len(cells) < 2:
                continue
            code = ''
            name = ''
            yariyil = None
            if code_idx >= 0 and code_idx < len(cells):
                code = (cells[code_idx].get_text(strip=True) or '')[:20]
            if name_idx >= 0 and name_idx < len(cells):
                name = (cells[name_idx].get_text(strip=True) or '').strip()[:150]
            if yariyil_idx >= 0 and yariyil_idx < len(cells):
                yariyil = parse_yariyil(cells[yariyil_idx].get_text())
            if not name:
                # İlk sütun ders adı olabilir
                name = (cells[0].get_text(strip=True) or '').strip()[:150]
            if name and len(name) > 2:
                rows_data.append({'code': code, 'name': name, 'yariyil': yariyil})
    return rows_data


def parse_ders_programi_table(soup, faculty, department):
    """
    Ders programı sayfasındaki tablolardan (gün, saat, ders adı) çıkarır.
    Returns: [ {'course_name': str, 'day': 1-5 (Pzt=1), 'start': time, 'end': time} ]
    """
    day_map = {
        'pazartesi': 1, 'pzt': 1, 'salı': 2, 'sali': 2, 'çarşamba': 3, 'carsamba': 3,
        'perşembe': 4, 'persembe': 4, 'cuma': 5,
        'monday': 1, 'tuesday': 2, 'wednesday': 3, 'thursday': 4, 'friday': 5,
    }
    time_re = re.compile(r'(\d{1,2})\s*[:.]\s*(\d{2})\s*[-–]\s*(\d{1,2})\s*[:.]\s*(\d{2})')
    rows_data = []
    for table in soup.find_all('table'):
        headers = [th.get_text(strip=True).lower() for th in (table.find('thead') or table).find_all(['th', 'td']) if th]
        # İlk satır bazen günler (Pazartesi, Salı, ...)
        for tr in table.find_all('tr'):
            cells = tr.find_all(['td', 'th'])
            for i, cell in enumerate(cells):
                text = (cell.get_text(strip=True) or '')
                # Saat formatı 09:00-10:00 veya 9.00-10.00
                time_m = time_re.search(text) or re.search(r'(\d{1,2})\s*[:.]\s*(\d{2})\s*[-–]', text)
                if time_m:
                    try:
                        h1, m1 = int(time_m.group(1)), int(time_m.group(2))
                        h2, m2 = (int(time_m.group(3)), int(time_m.group(4))) if time_m.lastindex >= 4 else (h1 + 1, 0)
                        start = time(h1, m1)
                        end = time(h2, m2)
                    except (IndexError, ValueError):
                        continue
                    # Gün: header'dan veya önceki hücreden
                    day = 1
                    if headers and i < len(headers):
                        h = headers[i]
                        for k, v in day_map.items():
                            if k in h:
                                day = v
                                break
                    # Ders adı: aynı hücrede saatten sonra veya child
                    name = re.sub(time_re, '', text).strip() or ''
                    for a in cell.find_all(['a', 'span', 'div']):
                        t = (a.get_text(strip=True) or '')
                        if len(t) > 3 and not re.match(r'^\d{1,2}\s*[:.]', t):
                            name = t[:150]
                            break
                    if name and len(name) > 2:
                        rows_data.append({'course_name': name, 'day': day, 'start': start, 'end': end})
    return rows_data


class Command(BaseCommand):
    help = 'MTÜ (Malatya Turgut Özal Üniversitesi) sitesinden müfredat ve ders programını çeker.'

    def add_arguments(self, parser):
        parser.add_argument('--year', default='2024-2025', help='Akademik yıl (örn: 2024-2025)')
        parser.add_argument('--faculty', default=None, help='Sadece bu fakülte kodu (ENG, SOC, ...)')
        parser.add_argument('--department', default=None, help='Sadece bu bölüm adı')
        parser.add_argument('--dry-run', action='store_true', help='Sadece çek, DB\'ye yazma')
        parser.add_argument('--insecure', action='store_true', help='SSL sertifika doğrulamasını atla (MTÜ sertifikası hatası için)')

    def handle(self, *args, **options):
        if not requests or not BeautifulSoup:
            self.stderr.write('Gerekli: pip install requests beautifulsoup4')
            return

        from courses.models import Semester, CurriculumCourse, CurriculumSchedule
        from courses.mtu_urls import MTU_CURRICULUM_URLS

        year = options['year']
        faculty_filter = (options['faculty'] or '').strip() or None
        dept_filter = (options['department'] or '').strip() or None
        dry_run = options['dry_run']
        verify_ssl = not options.get('insecure', False)

        stats = {'fetched': 0, 'courses_created': 0, 'schedules_created': 0, 'errors': []}

        for (faculty, department), items in MTU_CURRICULUM_URLS.items():
            if faculty_filter and faculty != faculty_filter:
                continue
            if dept_filter and department != dept_filter:
                continue

            for entry in items:
                url = entry.get('url')
                typ = entry.get('type', 'mufredat')
                if not url:
                    continue
                try:
                    html = fetch_html(url, verify_ssl=verify_ssl)
                    soup = BeautifulSoup(html, 'html.parser')
                    stats['fetched'] += 1
                except Exception as e:
                    stats['errors'].append(f"{url}: {e}")
                    continue

                if typ == 'mufredat':
                    rows = parse_mufredat_table(soup, faculty, department)
                    if dry_run:
                        self.stdout.write(f"[DRY-RUN] {department} mufredat: {len(rows)} ders")
                        continue
                    with transaction.atomic():
                        for r in rows:
                            yariyil = r.get('yariyil')
                            if not yariyil:
                                yariyil = 1
                            grade, period = YARIYIL_TO_GRADE_PERIOD.get(yariyil, (1, 'guz'))
                            sem, _ = Semester.objects.get_or_create(
                                academic_year=year, period=period,
                                defaults={'academic_year': year, 'period': period}
                            )
                            obj, created = CurriculumCourse.objects.update_or_create(
                                semester=sem,
                                faculty=faculty,
                                department=department,
                                grade=grade,
                                name=r['name'],
                                defaults={'code': (r.get('code') or '')[:20]}
                            )
                            if created:
                                stats['courses_created'] += 1

                elif typ == 'ders_programi':
                    rows = parse_ders_programi_table(soup, faculty, department)
                    if dry_run:
                        self.stdout.write(f"[DRY-RUN] {department} ders programı: {len(rows)} kayıt")
                        continue
                    # Ders programı -> CurriculumSchedule: CurriculumCourse ile eşleştirmek için
                    # ders adı + department + faculty ile CurriculumCourse bulunur; semester gerekir.
                    # Dönem bilgisi sayfada yoksa 2024-2025 Güz varsayalım
                    sem, _ = Semester.objects.get_or_create(
                        academic_year=year, period='guz',
                        defaults={'academic_year': year, 'period': 'guz'}
                    )
                    with transaction.atomic():
                        for r in rows:
                            name = (r.get('course_name') or '').strip()
                            if not name:
                                continue
                            # Eşleşen CurriculumCourse bul (bu bölüm/fakülte, herhangi sınıf)
                            cc = CurriculumCourse.objects.filter(
                                faculty=faculty, department=department,
                                semester=sem, name__icontains=name
                            ).first()
                            if not cc:
                                # Eşleşen yoksa bu bölüm için 1. sınıf dersi olarak oluştur
                                cc, _ = CurriculumCourse.objects.get_or_create(
                                    semester=sem, faculty=faculty, department=department,
                                    grade=1, name=name[:150],
                                    defaults={'code': ''}
                                )
                                stats['courses_created'] += 1
                            if cc:
                                _, created = CurriculumSchedule.objects.get_or_create(
                                    curriculum_course=cc,
                                    day_of_week=r.get('day', 1),
                                    start_time=r.get('start', time(9, 0)),
                                    end_time=r.get('end', time(10, 0)),
                                )
                                if created:
                                    stats['schedules_created'] += 1

        self.stdout.write(
            f"Sonuç: {stats['fetched']} sayfa çekildi, "
            f"{stats['courses_created']} müfredat dersi eklendi, "
            f"{stats['schedules_created']} ders programı eklendi."
        )
        for e in stats['errors']:
            self.stderr.write(f"Hata: {e}")

