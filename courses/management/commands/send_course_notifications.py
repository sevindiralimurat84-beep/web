from django.core.management.base import BaseCommand
from courses.models import Course
from courses.views import send_course_notifications


class Command(BaseCommand):
    help = 'Mevcut dersler için uygun öğrencilere bildirim gönder'

    def add_arguments(self, parser):
        parser.add_argument(
            '--course-id',
            type=int,
            help='Belirli bir ders ID\'si için bildirim gönder',
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Tüm dersler için bildirim gönder',
        )

    def handle(self, *args, **options):
        if options['course_id']:
            try:
                course = Course.objects.get(id=options['course_id'])
                send_course_notifications(course)
                self.stdout.write(
                    self.style.SUCCESS(
                        f'"{course.name}" dersi için bildirimler gönderildi.'
                    )
                )
            except Course.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Ders bulunamadı: {options["course_id"]}')
                )
        elif options['all']:
            courses = Course.objects.all()
            count = 0
            for course in courses:
                send_course_notifications(course)
                count += 1
            self.stdout.write(
                self.style.SUCCESS(f'{count} ders için bildirimler gönderildi.')
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    'Lütfen --course-id veya --all parametresini kullanın.'
                )
            )

































