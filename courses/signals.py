from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Course, Notification, Enrollment
from accounts.models import User, StudentProfile


@receiver(post_save, sender=Course)
def notify_students_new_course(sender, instance, created, **kwargs):
    """Yeni ders oluşturulduğunda ilgili öğrencilere bildirim gönder"""
    if created:
        # Normal öğrencilere bildirim gönder (misafir öğrenciler hariç)
        students = User.objects.filter(
            role=User.Roles.STUDENT,
            profile__faculty=instance.allowed_faculty,
            profile__department=instance.allowed_department,
            profile__grade=instance.allowed_grade,
            profile__is_completed=True
        )
        
        for student in students:
            Notification.objects.create(
                user=student,
                message=f"Yeni ders: {instance.name} (Kod: {instance.code})",
                url=f"/kurs/ders-detay/{instance.id}/"
            )

from django.dispatch import receiver
from .models import Course, Notification, Enrollment
from accounts.models import User, StudentProfile


@receiver(post_save, sender=Course)
def notify_students_new_course(sender, instance, created, **kwargs):
    """Yeni ders oluşturulduğunda ilgili öğrencilere bildirim gönder"""
    if created:
        # Normal öğrencilere bildirim gönder (misafir öğrenciler hariç)
        students = User.objects.filter(
            role=User.Roles.STUDENT,
            profile__faculty=instance.allowed_faculty,
            profile__department=instance.allowed_department,
            profile__grade=instance.allowed_grade,
            profile__is_completed=True
        )
        
        for student in students:
            Notification.objects.create(
                user=student,
                message=f"Yeni ders: {instance.name} (Kod: {instance.code})",
                url=f"/kurs/ders-detay/{instance.id}/"
            )






