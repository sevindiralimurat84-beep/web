from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils.crypto import get_random_string


class Course(models.Model):
    name = models.CharField(_('Ders Adı'), max_length=150)
    code = models.CharField(_('Kod'), max_length=8, unique=True, editable=False)
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('Hoca'),
        on_delete=models.CASCADE,
        related_name='taught_courses',
        limit_choices_to={'role': 'teacher'},
    )
    schedule = models.CharField(_('Ders Saati'), max_length=128, blank=True)
    course_date = models.DateField(_('Ders Tarihi'), null=True, blank=True)
    is_live = models.BooleanField(_('Canlı'), default=False)
    meet_link = models.URLField(_('Google Meet Linki'), blank=True, null=True, help_text=_('Ders başlatıldığında otomatik oluşturulur'))
    note = models.TextField(_('Not'), blank=True, default='')
    
    # Sınıf kısıtlamaları (Zorunlu)
    class Faculty(models.TextChoices):
        ENGINEERING = 'ENG', _('Mühendislik Fakültesi')
        ECONOMICS = 'ECO', _('İktisadi ve İdari Bilimler Fakültesi')
        HEALTH = 'HLT', _('Sağlık Bilimleri Fakültesi')
        OTHER = 'OTH', _('Diğer')
    
    allowed_faculty = models.CharField(
        _('Fakülte'),
        max_length=8,
        choices=Faculty.choices
    )
    allowed_department = models.CharField(_('Bölüm'), max_length=128)
    allowed_grade = models.PositiveSmallIntegerField(_('Sınıf'))

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = get_random_string(6).upper()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name}"
    class Meta:
        verbose_name = _('Ders')
        verbose_name_plural = _('Dersler')
        indexes = [
            models.Index(fields=['allowed_faculty', 'allowed_department', 'allowed_grade']),
            models.Index(fields=['teacher']),
            models.Index(fields=['course_date']),
            models.Index(fields=['is_live']),
        ]


class Enrollment(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', _('Onay Bekliyor')
        APPROVED = 'approved', _('Onaylandı')
        REJECTED = 'rejected', _('Reddedildi')

    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_('Öğrenci'), on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey(Course, verbose_name=_('Ders'), on_delete=models.CASCADE, related_name='enrollments')
    status = models.CharField(_('Durum'), max_length=16, choices=Status.choices, default=Status.APPROVED)
    created_at = models.DateTimeField(_('Oluşturma'), auto_now_add=True)

    class Meta:
        unique_together = ('user', 'course')
        verbose_name = _('Kayıt')
        verbose_name_plural = _('Kayıtlar')
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['course', 'status']),
            models.Index(fields=['created_at']),
        ]


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_('Kullanıcı'), on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(_('Mesaj'), max_length=255)
    url = models.CharField(_('Bağlantı'), max_length=255, blank=True)
    is_read = models.BooleanField(_('Okundu'), default=False)
    created_at = models.DateTimeField(_('Oluşturma'), auto_now_add=True)
    class Meta:
        verbose_name = _('Bildirim')
        verbose_name_plural = _('Bildirimler')
        indexes = [
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['created_at']),
        ]


class Attendance(models.Model):
    """Yoklama modeli"""
    class Status(models.TextChoices):
        PRESENT = 'present', _('Geldi')
        ABSENT = 'absent', _('Gelmedi')
        EXCUSED = 'excused', _('İzinli')

    course = models.ForeignKey(Course, verbose_name=_('Ders'), on_delete=models.CASCADE, related_name='attendances')
    student = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_('Öğrenci'), on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField(_('Tarih'))
    status = models.CharField(_('Durum'), max_length=16, choices=Status.choices, default=Status.ABSENT)
    created_at = models.DateTimeField(_('Oluşturma'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Güncelleme'), auto_now=True)

    class Meta:
        unique_together = ('course', 'student', 'date')
        verbose_name = _('Yoklama')
        verbose_name_plural = _('Yoklamalar')
        ordering = ['-date', 'student__first_name', 'student__last_name']
        indexes = [
            models.Index(fields=['course', 'date']),
            models.Index(fields=['student', 'date']),
        ]


class CourseMaterial(models.Model):
    """Ders materyalleri (video ve PDF)"""
    class MaterialType(models.TextChoices):
        VIDEO = 'video', _('Video')
        PDF = 'pdf', _('PDF')
    
    course = models.ForeignKey(Course, verbose_name=_('Ders'), on_delete=models.CASCADE, related_name='materials')
    title = models.CharField(_('Başlık'), max_length=200)
    material_type = models.CharField(_('Materyal Türü'), max_length=10, choices=MaterialType.choices)
    file = models.FileField(_('Dosya'), upload_to='course_materials/%Y/%m/%d/')
    description = models.TextField(_('Açıklama'), blank=True)
    uploaded_at = models.DateTimeField(_('Yüklenme Tarihi'), auto_now_add=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_('Yükleyen'), on_delete=models.CASCADE, related_name='uploaded_materials')
    
    class Meta:
        verbose_name = _('Ders Materyali')
        verbose_name_plural = _('Ders Materyalleri')
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['course', 'material_type']),
            models.Index(fields=['uploaded_at']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.get_material_type_display()})"


# Create your models here.

