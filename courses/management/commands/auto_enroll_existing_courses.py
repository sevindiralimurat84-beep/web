from django.core.management.base import BaseCommand
from courses.models import Course, Enrollment
from accounts.models import User


class Command(BaseCommand):
    help = 'Mevcut derslere uygun öğrencileri otomatik kaydeder'

    def handle(self, *args, **options):
        courses = Course.objects.all()
        total_enrolled = 0
        
        for course in courses:
            depts = course.target_departments if isinstance(course.target_departments, list) and course.target_departments else []
            grades = course.target_grades if isinstance(course.target_grades, list) and course.target_grades else []
            if depts or grades:
                qs = User.objects.filter(role=User.Roles.STUDENT, profile__is_completed=True)
                if depts:
                    qs = qs.filter(profile__department__in=depts)
                if grades:
                    qs = qs.filter(profile__grade__in=grades)
                students = qs.distinct()
            else:
                students = User.objects.filter(
                    role=User.Roles.STUDENT,
                    profile__faculty=course.allowed_faculty,
                    profile__department=course.allowed_department,
                    profile__grade=course.allowed_grade,
                    profile__is_completed=True
                )
            
            enrolled_count = 0
            for student in students:
                # Zaten kayıtlı değilse yeni enrollment oluştur
                enrollment, created = Enrollment.objects.get_or_create(
                    user=student,
                    course=course,
                    defaults={'status': Enrollment.Status.APPROVED}
                )
                
                if created:
                    enrolled_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'  - {student.get_full_name()} -> {course.name}'
                        )
                    )
            
            if enrolled_count > 0:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'\n{course.name}: {enrolled_count} öğrenci kaydedildi'
                    )
                )
                total_enrolled += enrolled_count
        
        if total_enrolled > 0:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nToplam: {total_enrolled} öğrenci kaydedildi'
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    '\nKayıt yapılacak öğrenci bulunamadı veya tüm öğrenciler zaten kayıtlı.'
                )
            )















