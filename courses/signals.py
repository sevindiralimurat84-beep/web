from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from .models import Course, Notification, Enrollment, Attendance, Exam
from accounts.models import User, StudentProfile
from courses.templatetags.date_filters import is_course_time_passed
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Course)
def auto_enroll_students_to_course(sender, instance, created, **kwargs):
    """Yeni ders oluşturulduğunda ilgili öğrencilere otomatik kayıt yap ve bildirim gönder"""
    if created:
        depts = instance.target_departments if isinstance(instance.target_departments, list) and instance.target_departments else []
        grades = instance.target_grades if isinstance(instance.target_grades, list) and instance.target_grades else []
        if depts or grades:
            qs = User.objects.filter(role=User.Roles.STUDENT, profile__is_completed=True)
            if depts:
                qs = qs.filter(profile__department__in=depts)
            if grades:
                qs = qs.filter(profile__grade__in=grades)
            normal_students = qs.distinct()
        else:
            normal_students = User.objects.filter(
                role=User.Roles.STUDENT,
                profile__faculty=instance.allowed_faculty,
                profile__department=instance.allowed_department,
                profile__grade=instance.allowed_grade,
                profile__is_completed=True
            )
        
        # Normal öğrenciler için otomatik onaylı kayıt
        for student in normal_students:
            enrollment, created_enrollment = Enrollment.objects.get_or_create(
                user=student,
                course=instance,
                defaults={'status': Enrollment.Status.APPROVED}
            )
            
            if created_enrollment:
                # Bildirim gönder - detaylı mesaj
                date_str = instance.course_date.strftime('%d.%m.%Y') if instance.course_date else 'Belirtilmemiş'
                schedule_str = instance.schedule if instance.schedule else 'Belirtilmemiş'
                message = (
                    f"Yeni ders: {instance.name}. "
                    f"Tarih: {date_str}, "
                    f"Saat: {schedule_str}, "
                    f"Kod: {instance.code}"
                )
                Notification.objects.create(
                    user=student,
                    message=message,
                    url=f"/kurs/ders-detay/{instance.id}/"
                )
        
        # Misafir öğrencilere sadece bildirim gönder (enrollment oluşturma, kendileri talep edecek)
        guest_students = User.objects.filter(
            role=User.Roles.GUEST_STUDENT,
            profile__is_completed=True
        )
        
        for guest_student in guest_students:
            # Sadece bildirim gönder, enrollment oluşturma
            date_str = instance.course_date.strftime('%d.%m.%Y') if instance.course_date else 'Belirtilmemiş'
            schedule_str = instance.schedule if instance.schedule else 'Belirtilmemiş'
            message = (
                f"Yeni ders: {instance.name}. "
                f"Tarih: {date_str}, "
                f"Saat: {schedule_str}, "
                f"Kod: {instance.code} - Katılım talebi gönderebilirsiniz"
            )
            Notification.objects.create(
                user=guest_student,
                message=message,
                url=f"/kurs/ders-detay/{instance.id}/"
            )


@receiver(post_save, sender=Course)
def auto_close_passed_courses(sender, instance, created, **kwargs):
    """Zamanı geçen derslerin is_live durumunu otomatik olarak kapat"""
    # Ders zamanı geçmiş mi kontrol et
    if is_course_time_passed(instance):
        # Eğer ders hala canlı olarak işaretlenmişse, kapat
        if instance.is_live:
            # update_fields kullanarak sadece is_live'ı güncelle (sonsuz döngüyü önlemek için)
            # Signal'in tekrar tetiklenmesini önlemek için update() kullanıyoruz
            Course.objects.filter(id=instance.id, is_live=True).update(is_live=False)
            logger.info(f"Zamanı geçen ders otomatik olarak kapatıldı: {instance.name} (ID: {instance.id})")


@receiver(post_save, sender=Course)
def auto_create_attendance_for_passed_courses(sender, instance, created, **kwargs):
    """Zamanı geçen dersler için otomatik yoklama kaydı oluştur"""
    # Ders zamanı geçmiş mi kontrol et
    if not is_course_time_passed(instance):
        return
    
    # Ders tarihi ve saati olmalı
    if not instance.course_date or not instance.schedule:
        return
    
    # Derse kayıtlı onaylanmış öğrencileri al
    enrollments = Enrollment.objects.filter(
        course=instance,
        status=Enrollment.Status.APPROVED
    ).select_related('user')
    
    if not enrollments.exists():
        return
    
    # Ders tarihi için yoklama kaydı oluştur
    attendance_date = instance.course_date
    
    # Bu tarih için zaten yoklama kaydı var mı kontrol et
    existing_attendances = Attendance.objects.filter(
        course=instance,
        date=attendance_date
    )
    
    if existing_attendances.exists():
        # Zaten yoklama kaydı varsa, sadece eksik öğrenciler için oluştur
        existing_students = existing_attendances.values_list('student_id', flat=True)
        new_enrollments = enrollments.exclude(user_id__in=existing_students)
        
        for enrollment in new_enrollments:
            Attendance.objects.get_or_create(
                course=instance,
                student=enrollment.user,
                date=attendance_date,
                defaults={'status': Attendance.Status.ABSENT}  # Varsayılan olarak gelmedi
            )
            logger.info(f"Otomatik yoklama kaydı oluşturuldu: {enrollment.user.get_full_name()} - {instance.name} ({attendance_date})")
    else:
        # Hiç yoklama kaydı yoksa, tüm öğrenciler için oluştur
        for enrollment in enrollments:
            Attendance.objects.get_or_create(
                course=instance,
                student=enrollment.user,
                date=attendance_date,
                defaults={'status': Attendance.Status.ABSENT}  # Varsayılan olarak gelmedi
            )
        logger.info(f"Otomatik yoklama kayıtları oluşturuldu: {instance.name} ({attendance_date}) - {enrollments.count()} öğrenci")


@receiver(post_save, sender=StudentProfile)
def auto_enroll_student_to_courses(sender, instance, created, **kwargs):
    """Öğrenci profili tamamlandığında veya güncellendiğinde ilgili derslere otomatik kayıt yap"""
    # Sadece normal öğrenciler için (misafir öğrenciler hariç)
    if instance.user.role != User.Roles.STUDENT:
        return
    
    # Profil tamamlanmış olmalı
    if not instance.is_completed:
        return
    
    # Fakülte, bölüm ve sınıf bilgileri olmalı
    if not instance.faculty or not instance.department or not instance.grade:
        return
    
    # Bu öğrenciye uygun dersleri bul
    matching_courses = Course.objects.filter(
        allowed_faculty=instance.faculty,
        allowed_department=instance.department,
        allowed_grade=instance.grade
    )
    
    enrolled_count = 0
    for course in matching_courses:
        # Zaten kayıtlı değilse yeni enrollment oluştur
        enrollment, created_enrollment = Enrollment.objects.get_or_create(
            user=instance.user,
            course=course,
            defaults={'status': Enrollment.Status.APPROVED}
        )
        
        if created_enrollment:
            enrolled_count += 1
            # Bildirim gönder
            Notification.objects.create(
                user=instance.user,
                message=f"Yeni ders: {course.name} (Kod: {course.code})",
                url=f"/kurs/ders-detay/{course.id}/"
            )
            logger.info(f"Öğrenci otomatik olarak derse kaydedildi: {instance.user.get_full_name()} -> {course.name}")
    
    if enrolled_count > 0:
        logger.info(f"Öğrenci {instance.user.get_full_name()} için {enrolled_count} ders otomatik olarak eklendi")


@receiver(post_save, sender=Enrollment)
def auto_add_student_to_attendance(sender, instance, created, **kwargs):
    """Enrollment onaylandığında öğrenciyi yoklamaya ekle - Dinamik yoklama listesi için"""
    # Sadece onaylanmış kayıtlar için
    if instance.status != Enrollment.Status.APPROVED:
        return
    
    course = instance.course
    student = instance.user
    
    # Ders tarihi olmalı (saat zorunlu değil)
    if not course.course_date:
        return
    
    attendance_date = course.course_date
    
    # Bu öğrenci için bu tarihte yoklama kaydı var mı kontrol et
    # Yoklama kaydı her zaman oluşturulur (dinamik liste için)
    attendance, created_attendance = Attendance.objects.get_or_create(
        course=course,
        student=student,
        date=attendance_date,
        defaults={'status': Attendance.Status.ABSENT}  # Varsayılan olarak gelmedi
    )
    
    if created_attendance:
        logger.info(f"Öğrenci yoklamaya eklendi: {student.get_full_name()} -> {course.name} ({attendance_date})")


@receiver(post_save, sender=Exam)
def notify_students_about_exam(sender, instance, created, **kwargs):
    """Yeni sınav oluşturulduğunda öğrencilere bildirim gönder ve otomatik kayıt sağla"""
    if created:
        course = instance.course
        
        # Dersin bölüm ve sınıfına ait öğrencileri bul
        # Normal öğrenciler (profil tamamlanmış olanlar)
        normal_students = User.objects.filter(
            role=User.Roles.STUDENT,
            profile__faculty=course.allowed_faculty,
            profile__department=course.allowed_department,
            profile__grade=course.allowed_grade,
            profile__is_completed=True
        )
        
        # Normal öğrenciler için otomatik kayıt ve bildirim
        for student in normal_students:
            # Derse kayıtlı değilse otomatik kayıt yap
            enrollment, created_enrollment = Enrollment.objects.get_or_create(
                user=student,
                course=course,
                defaults={'status': Enrollment.Status.APPROVED}
            )
            
            # Bildirim gönder
            Notification.objects.create(
                user=student,
                message=f"Yeni sınav: {instance.title} - {instance.course.name}",
                url=f"/kurs/sinavlar/"
            )
            
            if created_enrollment:
                logger.info(f"Öğrenci otomatik olarak derse kaydedildi: {student.get_full_name()} -> {course.name} (Sınav: {instance.title})")
            logger.info(f"Sınav bildirimi gönderildi: {student.get_full_name()} -> {instance.title}")
        
        # Misafir öğrencilere sadece bildirim gönder (enrollment oluşturma, kendileri talep edecek)
        guest_students = User.objects.filter(
            role=User.Roles.GUEST_STUDENT,
            profile__is_completed=True
        )
        
        for guest_student in guest_students:
            # Sadece bildirim gönder
            Notification.objects.create(
                user=guest_student,
                message=f"Yeni sınav: {instance.title} - {instance.course.name} - Katılım talebi gönderebilirsiniz",
                url=f"/kurs/sinavlar/"
            )
            logger.info(f"Sınav bildirimi gönderildi (misafir): {guest_student.get_full_name()} -> {instance.title}")


@receiver(pre_save, sender=Exam)
def auto_manage_exam_status(sender, instance, **kwargs):
    """Sınav zamanına göre otomatik olarak aktif/pasif yap"""
    from django.utils import timezone
    
    now = timezone.now()
    
    # Sınav zamanı gelmişse ve bitmemişse aktif yap
    if instance.start_date <= now <= instance.end_date:
        instance.is_active = True
    # Sınav zamanı geçmişse pasif yap
    elif now > instance.end_date:
        instance.is_active = False
    # Sınav zamanı henüz gelmemişse pasif yap
    elif now < instance.start_date:
        instance.is_active = False


@receiver(pre_save, sender=Enrollment)
def update_enrollment_status(sender, instance, **kwargs):
    """Enrollment durumu değiştiğinde yoklamayı güncelle"""
    # Eğer enrollment zaten var ve durumu değişiyorsa
    if instance.pk:
        try:
            old_instance = Enrollment.objects.get(pk=instance.pk)
            # Durum PENDING'den APPROVED'e değişiyorsa
            if old_instance.status == Enrollment.Status.PENDING and instance.status == Enrollment.Status.APPROVED:
                # Yoklamaya ekleme işlemi post_save'de yapılacak
                pass
        except Enrollment.DoesNotExist:
            pass
