from django.core.management.base import BaseCommand
from courses.models import Course, Enrollment
from accounts.models import User


class Command(BaseCommand):
    help = 'Mevcut derslere uygun öğrencileri otomatik kaydeder'

    def handle(self, *args, **options):
        courses = Course.objects.all()
        total_enrolled = 0
        
        for course in courses:
            # Normal öğrencileri bul (misafir öğrenciler hariç, profil tamamlanmış olanlar)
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















