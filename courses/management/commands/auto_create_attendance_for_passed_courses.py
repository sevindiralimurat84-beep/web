from django.core.management.base import BaseCommand
from django.utils import timezone
from courses.models import Course, Enrollment, Attendance
from courses.templatetags.date_filters import is_course_time_passed
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Zamanı geçen dersler için otomatik yoklama kaydı oluştur'

    def handle(self, *args, **options):
        self.stdout.write('Zamanı geçen dersler için yoklama kayıtları oluşturuluyor...')
        
        # Tüm dersleri al
        courses = Course.objects.all().select_related('teacher').prefetch_related('enrollments')
        
        total_created = 0
        total_updated = 0
        
        for course in courses:
            # Ders zamanı geçmiş mi kontrol et
            if not is_course_time_passed(course):
                continue
            
            # Ders tarihi ve saati olmalı
            if not course.course_date or not course.schedule:
                continue
            
            # Derse kayıtlı onaylanmış öğrencileri al
            enrollments = Enrollment.objects.filter(
                course=course,
                status=Enrollment.Status.APPROVED
            ).select_related('user')
            
            if not enrollments.exists():
                continue
            
            # Ders tarihi için yoklama kaydı oluştur
            attendance_date = course.course_date
            
            # Bu tarih için zaten yoklama kaydı var mı kontrol et
            existing_attendances = Attendance.objects.filter(
                course=course,
                date=attendance_date
            )
            
            if existing_attendances.exists():
                # Zaten yoklama kaydı varsa, sadece eksik öğrenciler için oluştur
                existing_students = existing_attendances.values_list('student_id', flat=True)
                new_enrollments = enrollments.exclude(user_id__in=existing_students)
                
                for enrollment in new_enrollments:
                    Attendance.objects.create(
                        course=course,
                        student=enrollment.user,
                        date=attendance_date,
                        status=Attendance.Status.ABSENT  # Varsayılan olarak gelmedi
                    )
                    total_created += 1
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'  - {enrollment.user.get_full_name()} için yoklama kaydı oluşturuldu: {course.name} ({attendance_date})'
                        )
                    )
            else:
                # Hiç yoklama kaydı yoksa, tüm öğrenciler için oluştur
                for enrollment in enrollments:
                    Attendance.objects.create(
                        course=course,
                        student=enrollment.user,
                        date=attendance_date,
                        status=Attendance.Status.ABSENT  # Varsayılan olarak gelmedi
                    )
                    total_created += 1
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'{course.name} ({attendance_date}): {enrollments.count()} öğrenci için yoklama kaydı oluşturuldu'
                    )
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nToplam {total_created} yoklama kaydı oluşturuldu.'
            )
        )












