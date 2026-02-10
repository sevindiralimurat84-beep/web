"""
Site Ayarları'nın her çağrıda veritabanından okunduğunu test eder.
Kullanım: python manage.py check_site_settings

Panelde Site Ayarları'ndan bir değeri değiştirip kaydedin, bu komutu tekrar çalıştırın.
Değerler güncellenmiş olmalı (sunucu yeniden başlatmaya gerek yok).
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Site Ayarları'nın anlık okunduğunu test eder (panelde değişiklik → komutu tekrar çalıştırın)"

    def handle(self, *args, **options):
        try:
            from ozal_online.models import SiteSettings
            s = SiteSettings.load()
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"SiteSettings yüklenemedi: {e}"))
            return

        self.stdout.write("\n" + "="*60)
        self.stdout.write("SITE AYARLARI (şu an veritabanından okunan değerler)")
        self.stdout.write("="*60)
        self.stdout.write("\n  [Site Bilgileri]")
        self.stdout.write(f"    site_name         = {repr(s.site_name)}")
        self.stdout.write(f"    university_name   = {repr(s.university_name)}")
        self.stdout.write(f"    platform_name     = {repr(s.platform_name)}")
        self.stdout.write("\n  [Görünüm]")
        self.stdout.write(f"    primary_color     = {s.primary_color}")
        self.stdout.write(f"    secondary_color  = {s.secondary_color}")
        self.stdout.write("\n  [E-posta]")
        self.stdout.write(f"    email_enabled     = {s.email_enabled}")
        self.stdout.write(f"    email_host        = {repr(s.email_host or '')}")
        self.stdout.write(f"    email_port        = {s.email_port}")
        self.stdout.write(f"    email_host_user   = {repr((s.email_host_user or '')[:20] + ('...' if (s.email_host_user or '') and len(s.email_host_user or '') > 20 else ''))}")
        self.stdout.write(f"    şifre ayarlı mı   = {'Evet' if (s.email_host_password or '').strip() else 'Hayır'}")
        self.stdout.write("\n" + "="*60)
        self.stdout.write("Test: Panelde bu değerlerden birini değiştirip kaydedin,")
        self.stdout.write("      sonra bu komutu tekrar çalıştırın. Değişiklik görünmeli.")
        self.stdout.write("="*60 + "\n")
