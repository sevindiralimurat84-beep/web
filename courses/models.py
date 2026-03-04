from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils.crypto import get_random_string


class Semester(models.Model):
    """Akademik dönem (Güz/Bahar)"""
    class Period(models.TextChoices):
        FALL = 'guz', _('Güz')
        SPRING = 'bahar', _('Bahar')
    
    academic_year = models.CharField(_('Akademik Yıl'), max_length=9, help_text=_('Örn: 2024-2025'))
    period = models.CharField(_('Dönem'), max_length=10, choices=Period.choices)
    
    class Meta:
        verbose_name = _('Dönem')
        verbose_name_plural = _('Dönemler')
        unique_together = ('academic_year', 'period')
        ordering = ['-academic_year', 'period']
    
    def __str__(self):
        return f"{self.academic_year} {self.get_period_display()}"


class CurriculumCourse(models.Model):
    """Müfredat dersi - bölüm/sınıf/döneme göre ders tanımı"""
    semester = models.ForeignKey(
        Semester,
        on_delete=models.CASCADE,
        related_name='curriculum_courses',
        verbose_name=_('Dönem')
    )
    name = models.CharField(_('Ders Adı'), max_length=150)
    code = models.CharField(_('Ders Kodu'), max_length=20, blank=True)
    
    # Course.Faculty ile uyum için aynı choices
    class Faculty(models.TextChoices):
        ENGINEERING = 'ENG', _('Mühendislik ve Doğa Bilimleri Fakültesi')
        HEALTH = 'HLT', _('Sağlık Bilimleri Fakültesi')
        ART = 'ART', _('Sanat Tasarım ve Mimarlık Fakültesi')
        SOCIAL = 'SOC', _('Sosyal ve Beşeri Bilimler Fakültesi')
        AGRICULTURE = 'AGR', _('Ziraat Fakültesi')
        AVIATION = 'AVI', _('Sivil Havacılık Yüksekokulu')
        MEDICINE = 'MED', _('Tıp Fakültesi')
        OTHER = 'OTH', _('Diğer')
        SHM = 'SHM', _('Sağlık Hizmetleri Meslek Yüksekokulu')
        YMY = 'YMY', _('Yeşilyurt Meslek Yüksekokulu')
        AMY = 'AMY', _('Akçadağ Meslek Yüksekokulu')
        ARY = 'ARY', _('Arapgir Meslek Yüksekokulu')
        BMY = 'BMY', _('Battalgazi Meslek Yüksekokulu')
        DBI = 'DBI', _('Darende Bekir Ilıcak Meslek Yüksekokulu')
        DVK = 'DVK', _('Doğanşehir Vahap Küçük Meslek Yüksekokulu')
        HES = 'HES', _('Hekimhan Mehmet Emin Sungur Meslek Yüksekokulu')
        IYB = 'IYB', _('İşletme ve Yönetim Bilimleri Fakültesi')
        KTO = 'KTO', _('Kale Turizm ve Otel İşletmeciliği Meslek Yüksekokulu')
        LEE = 'LEE', _('Lisansüstü Eğitim Enstitüsü')
        REK = 'REK', _('Rektörlük')
    
    faculty = models.CharField(_('Fakülte'), max_length=8, choices=Faculty.choices)
    department = models.CharField(_('Bölüm'), max_length=128)
    grade = models.PositiveSmallIntegerField(_('Sınıf'))
    
    class Meta:
        verbose_name = _('Müfredat Dersi')
        verbose_name_plural = _('Müfredat Dersleri')
        ordering = ['semester', 'faculty', 'department', 'grade', 'name']
        indexes = [
            models.Index(fields=['semester', 'faculty', 'department', 'grade']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.department} {self.grade}. Sınıf)"


class CurriculumSchedule(models.Model):
    """Müfredat ders programı - hangi gün/saatte"""
    class Day(models.IntegerChoices):
        MONDAY = 1, _('Pazartesi')
        TUESDAY = 2, _('Salı')
        WEDNESDAY = 3, _('Çarşamba')
        THURSDAY = 4, _('Perşembe')
        FRIDAY = 5, _('Cuma')
    
    curriculum_course = models.ForeignKey(
        CurriculumCourse,
        on_delete=models.CASCADE,
        related_name='schedules',
        verbose_name=_('Müfredat Dersi')
    )
    day_of_week = models.PositiveSmallIntegerField(_('Gün'), choices=Day.choices)
    start_time = models.TimeField(_('Başlangıç'))
    end_time = models.TimeField(_('Bitiş'))
    
    class Meta:
        verbose_name = _('Ders Programı')
        verbose_name_plural = _('Ders Programları')
        ordering = ['curriculum_course', 'day_of_week', 'start_time']
    
    def __str__(self):
        from django.utils.dateformat import time_format
        return f"{self.curriculum_course.name} - {self.get_day_of_week_display()} {self.start_time.strftime('%H:%M')}-{self.end_time.strftime('%H:%M')}"


class Course(models.Model):
    name = models.CharField(_('Ders Adı'), max_length=150)
    code = models.CharField(_('Kod'), max_length=8, unique=True, editable=False)
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('Akademisyen'),
        on_delete=models.CASCADE,
        related_name='taught_courses',
        limit_choices_to={'role': 'teacher'},
    )
    semester = models.ForeignKey(
        Semester,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='courses',
        verbose_name=_('Dönem')
    )
    curriculum_course = models.ForeignKey(
        CurriculumCourse,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='course_instances',
        verbose_name=_('Müfredat Dersi')
    )
    schedule = models.CharField(_('Ders Saati'), max_length=128, blank=True)
    course_date = models.DateField(_('Ders Tarihi'), null=True, blank=True)
    is_live = models.BooleanField(_('Canlı'), default=False)
    is_finished = models.BooleanField(_('Bitirildi'), default=False, help_text=_('Ders bitirildi mi?'))
    meet_link = models.URLField(_('Google Meet Linki'), blank=True, null=True, help_text=_('Ders başlatıldığında otomatik oluşturulur'))
    google_event_id = models.CharField(_('Google Calendar Event ID'), max_length=255, blank=True, null=True, help_text=_('Google Calendar event ID\'si'))
    note = models.TextField(_('Not'), blank=True, default='')
    
    # Sınıf kısıtlamaları (Zorunlu)
    class Faculty(models.TextChoices):
        ENGINEERING = 'ENG', _('Mühendislik ve Doğa Bilimleri Fakültesi')
        HEALTH = 'HLT', _('Sağlık Bilimleri Fakültesi')
        ART = 'ART', _('Sanat Tasarım ve Mimarlık Fakültesi')
        SOCIAL = 'SOC', _('Sosyal ve Beşeri Bilimler Fakültesi')
        AGRICULTURE = 'AGR', _('Ziraat Fakültesi')
        AVIATION = 'AVI', _('Sivil Havacılık Yüksekokulu')
        MEDICINE = 'MED', _('Tıp Fakültesi')
        OTHER = 'OTH', _('Diğer')
        SHM = 'SHM', _('Sağlık Hizmetleri Meslek Yüksekokulu')
        YMY = 'YMY', _('Yeşilyurt Meslek Yüksekokulu')
        AMY = 'AMY', _('Akçadağ Meslek Yüksekokulu')
        ARY = 'ARY', _('Arapgir Meslek Yüksekokulu')
        BMY = 'BMY', _('Battalgazi Meslek Yüksekokulu')
        DBI = 'DBI', _('Darende Bekir Ilıcak Meslek Yüksekokulu')
        DVK = 'DVK', _('Doğanşehir Vahap Küçük Meslek Yüksekokulu')
        HES = 'HES', _('Hekimhan Mehmet Emin Sungur Meslek Yüksekokulu')
        IYB = 'IYB', _('İşletme ve Yönetim Bilimleri Fakültesi')
        KTO = 'KTO', _('Kale Turizm ve Otel İşletmeciliği Meslek Yüksekokulu')
        LEE = 'LEE', _('Lisansüstü Eğitim Enstitüsü')
        REK = 'REK', _('Rektörlük')
    
    allowed_faculty = models.CharField(
        _('Fakülte'),
        max_length=8,
        choices=Faculty.choices
    )
    allowed_department = models.CharField(_('Bölüm'), max_length=128)
    allowed_grade = models.PositiveSmallIntegerField(_('Sınıf'))
    # Özel ders: birden fazla bölüm ve sınıf (boş değilse bunlar kullanılır; yoksa yukarıdaki tek değerler)
    target_departments = models.JSONField(
        _('Hedef bölümler'),
        default=list,
        blank=True,
        help_text=_('Birden fazla bölüm seçilebilir; boşsa allowed_department kullanılır.')
    )
    target_grades = models.JSONField(
        _('Hedef sınıflar'),
        default=list,
        blank=True,
        help_text=_('Birden fazla sınıf (1-6) seçilebilir; boşsa allowed_grade kullanılır.')
    )

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = get_random_string(6).upper()
        super().save(*args, **kwargs)

    def student_eligible(self, user):
        """Öğrenci bu derse (bölüm/sınıf kısıtına) uyuyor mu? Profil varsa target veya tek alanlara bakılır."""
        from accounts.models import StudentProfile
        try:
            profile = user.profile
        except (StudentProfile.DoesNotExist, AttributeError):
            return False
        depts = self.target_departments if isinstance(self.target_departments, list) else []
        grades = self.target_grades if isinstance(self.target_grades, list) else []
        if depts or grades:
            if depts and profile.department not in depts:
                return False
            if grades and profile.grade not in grades:
                return False
            return True
        return (
            profile.faculty == self.allowed_faculty
            and profile.department == self.allowed_department
            and profile.grade == self.allowed_grade
        )

    def is_teacher(self, user):
        """Kullanıcı bu dersin ana akademisyeni veya ek akademisyeni mi?"""
        if not user or not getattr(user, 'is_authenticated', False):
            return False
        if self.teacher_id == user.id:
            return True
        return self.co_teachers.filter(user=user).exists()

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


class CourseCoTeacher(models.Model):
    """Derse eklenen ek akademisyen (ana akademisyen dışında)."""
    course = models.ForeignKey(
        Course,
        verbose_name=_('Ders'),
        on_delete=models.CASCADE,
        related_name='co_teachers'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('Akademisyen'),
        on_delete=models.CASCADE,
        related_name='co_taught_courses',
        limit_choices_to={'role': 'teacher'},
    )
    added_at = models.DateTimeField(_('Eklenme'), auto_now_add=True)

    class Meta:
        verbose_name = _('Derse Eklenen Akademisyen')
        verbose_name_plural = _('Derse Eklenen Akademisyenler')
        ordering = ['added_at']
        unique_together = ('course', 'user')
        indexes = [
            models.Index(fields=['course']),
            models.Index(fields=['user']),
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
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['created_at']),
            models.Index(fields=['user', 'is_read', '-created_at']),
        ]


class CourseAnnouncement(models.Model):
    """Ders bazlı duyuru; öğrencilere bildirim düşer."""
    course = models.ForeignKey(
        Course,
        verbose_name=_('Ders'),
        on_delete=models.CASCADE,
        related_name='announcements'
    )
    title = models.CharField(_('Başlık'), max_length=200)
    message = models.TextField(_('İçerik'))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('Oluşturan'),
        on_delete=models.CASCADE,
        related_name='created_announcements'
    )
    created_at = models.DateTimeField(_('Oluşturulma'), auto_now_add=True)

    class Meta:
        verbose_name = _('Ders duyurusu')
        verbose_name_plural = _('Ders duyuruları')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['course']),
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
    """Ders materyalleri (video, PDF, slayt, döküman, görsel)"""
    class MaterialType(models.TextChoices):
        VIDEO = 'video', _('Video')
        PDF = 'pdf', _('PDF')
        SLIDES = 'slides', _('Slayt')
        DOCUMENT = 'document', _('Döküman')
        IMAGE = 'image', _('Görsel')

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


class CourseMaterialDownload(models.Model):
    """Materyal indirme kaydı: öğrenci materyali indirdiğinde loglanır (log ekranı için IP, user-agent)."""
    material = models.ForeignKey(
        CourseMaterial,
        verbose_name=_('Materyal'),
        on_delete=models.CASCADE,
        related_name='download_logs'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('İndiren'),
        on_delete=models.CASCADE,
        related_name='material_downloads'
    )
    downloaded_at = models.DateTimeField(_('İndirme tarihi'), auto_now_add=True)
    ip_address = models.CharField(_('IP adresi'), max_length=45, blank=True)
    user_agent = models.CharField(_('Tarayıcı/Cihaz'), max_length=500, blank=True)

    class Meta:
        verbose_name = _('Materyal indirme kaydı')
        verbose_name_plural = _('Materyal indirme kayıtları')
        ordering = ['-downloaded_at']
        indexes = [
            models.Index(fields=['material']),
            models.Index(fields=['user', 'material']),
        ]


class CourseRecording(models.Model):
    """Ders kaydı (Meet vb. kayıtları): Hoca yükler, öğrenciler izler."""
    course = models.ForeignKey(
        Course,
        verbose_name=_('Ders'),
        on_delete=models.CASCADE,
        related_name='recordings'
    )
    title = models.CharField(_('Başlık'), max_length=200)
    description = models.TextField(_('Açıklama'), blank=True)
    file = models.FileField(_('Video dosyası'), upload_to='course_recordings/%Y/%m/%d/')
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('Yükleyen'),
        on_delete=models.CASCADE,
        related_name='uploaded_recordings'
    )
    uploaded_at = models.DateTimeField(_('Yüklenme'), auto_now_add=True)

    class Meta:
        verbose_name = _('Ders kaydı')
        verbose_name_plural = _('Ders kayıtları')
        ordering = ['-uploaded_at']
        indexes = [models.Index(fields=['course'])]

    def __str__(self):
        return f"{self.title} ({self.course.name})"


class CourseRecordingView(models.Model):
    """Ders kaydı izleme kaydı: Öğrenci kaydı izlediğinde loglanır."""
    recording = models.ForeignKey(
        CourseRecording,
        verbose_name=_('Kayıt'),
        on_delete=models.CASCADE,
        related_name='view_logs'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('İzleyen'),
        on_delete=models.CASCADE,
        related_name='recording_views'
    )
    viewed_at = models.DateTimeField(_('İzleme tarihi'), auto_now_add=True)

    class Meta:
        verbose_name = _('Kayıt izleme')
        verbose_name_plural = _('Kayıt izlemeleri')
        ordering = ['-viewed_at']
        indexes = [
            models.Index(fields=['recording']),
            models.Index(fields=['user', 'recording']),
        ]


class Exam(models.Model):
    """Sınav modeli"""
    course = models.ForeignKey(Course, verbose_name=_('Ders'), on_delete=models.CASCADE, related_name='exams')
    title = models.CharField(_('Sınav Başlığı'), max_length=200)
    description = models.TextField(_('Açıklama'), blank=True)
    duration = models.PositiveIntegerField(_('Süre (dakika)'), help_text=_('Sınav süresi dakika cinsinden'))
    total_questions = models.PositiveIntegerField(_('Toplam Soru Sayısı'))
    passing_score = models.PositiveIntegerField(_('Geçme Notu'), default=50, help_text=_('Yüzde olarak'))
    is_active = models.BooleanField(_('Aktif'), default=True, help_text=_('Sınav aktif mi?'))
    allow_going_back = models.BooleanField(
        _('Önceki soruya dönüş'),
        default=True,
        help_text=_('Öğrenciler önceki soruya dönebilsin mi? (Hayır ise sadece sonraki soru butonu gösterilir)')
    )
    shuffle_questions = models.BooleanField(
        _('Soruları karıştır'),
        default=False,
        help_text=_('Seçilirse öğrenciler soruları karışık sırada görür.')
    )
    start_date = models.DateTimeField(_('Başlangıç Tarihi'))
    end_date = models.DateTimeField(_('Bitiş Tarihi'))
    created_at = models.DateTimeField(_('Oluşturma Tarihi'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Güncelleme Tarihi'), auto_now=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_('Oluşturan'), on_delete=models.CASCADE, related_name='created_exams')
    
    class Meta:
        verbose_name = _('Sınav')
        verbose_name_plural = _('Sınavlar')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['course', 'is_active']),
            models.Index(fields=['start_date', 'end_date']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.course.name}"
    
    def get_total_participants(self):
        """Sınava katılan toplam öğrenci sayısı"""
        return self.results.count()

    def get_average_score(self):
        """Ortalama puan (DB agregasyonu - büyük sonuç setlerinde performanslı)"""
        from django.db.models import Avg
        avg = self.results.aggregate(avg_score=Avg('score'))['avg_score']
        return round(float(avg or 0), 2)


class Question(models.Model):
    """Sınav sorusu"""
    class QuestionType(models.TextChoices):
        MULTIPLE_CHOICE = 'multiple_choice', _('Çoktan seçmeli (şıklı)')
        TRUE_FALSE = 'true_false', _('Doğru / Yanlış')
        FILL_BLANK = 'fill_blank', _('Boşluk doldurma')
        OPEN_ENDED = 'open_ended', _('Açık uçlu (hoca puanlar)')

    exam = models.ForeignKey(Exam, verbose_name=_('Sınav'), on_delete=models.CASCADE, related_name='questions')
    question_type = models.CharField(
        _('Soru tipi'),
        max_length=20,
        choices=QuestionType.choices,
        default=QuestionType.MULTIPLE_CHOICE,
    )
    question_text = models.TextField(_('Soru Metni'))
    question_image = models.ImageField(_('Soru Fotoğrafı'), upload_to='exam_questions/%Y/%m/%d/', blank=True, null=True)
    order = models.PositiveIntegerField(_('Sıra'), default=1)
    points = models.PositiveIntegerField(_('Puan'), default=1)
    created_at = models.DateTimeField(_('Oluşturma Tarihi'), auto_now_add=True)
    
    class Meta:
        verbose_name = _('Soru')
        verbose_name_plural = _('Sorular')
        ordering = ['order', 'id']
        indexes = [
            models.Index(fields=['exam', 'order']),
        ]
    
    def __str__(self):
        return f"{self.exam.title} - Soru {self.order}"


class Answer(models.Model):
    """Soru cevabı (çoktan seçmeli)"""
    question = models.ForeignKey(Question, verbose_name=_('Soru'), on_delete=models.CASCADE, related_name='answers')
    answer_text = models.CharField(_('Cevap Metni'), max_length=500)
    is_correct = models.BooleanField(_('Doğru Cevap'), default=False)
    order = models.PositiveIntegerField(_('Sıra'), default=1)
    
    class Meta:
        verbose_name = _('Cevap')
        verbose_name_plural = _('Cevaplar')
        ordering = ['order', 'id']
        indexes = [
            models.Index(fields=['question', 'is_correct']),
        ]
    
    def __str__(self):
        return f"{self.question} - {self.answer_text[:50]}"


class ExamResult(models.Model):
    """Öğrenci sınav sonucu"""
    exam = models.ForeignKey(Exam, verbose_name=_('Sınav'), on_delete=models.CASCADE, related_name='results')
    student = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_('Öğrenci'), on_delete=models.CASCADE, related_name='exam_results')
    score = models.DecimalField(_('Puan'), max_digits=5, decimal_places=2, default=0)
    correct_answers = models.PositiveIntegerField(_('Doğru Cevap Sayısı'), default=0)
    wrong_answers = models.PositiveIntegerField(_('Yanlış Cevap Sayısı'), default=0)
    total_questions = models.PositiveIntegerField(_('Toplam Soru Sayısı'), default=0)
    started_at = models.DateTimeField(_('Başlangıç Zamanı'), auto_now_add=True)
    completed_at = models.DateTimeField(_('Tamamlanma Zamanı'), null=True, blank=True)
    is_passed = models.BooleanField(_('Geçti'), default=False)
    results_published = models.BooleanField(
        _('Sonuçlar yayınlandı'),
        default=False,
        help_text=_('Hoca sonuçları yayınladığında True; öğrenci sonucu ancak o zaman görür.')
    )
    
    class Meta:
        verbose_name = _('Sınav Sonucu')
        verbose_name_plural = _('Sınav Sonuçları')
        unique_together = ('exam', 'student')
        ordering = ['-completed_at', '-started_at']
        indexes = [
            models.Index(fields=['exam', 'student']),
            models.Index(fields=['score']),
        ]
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.exam.title} - {self.score}%"
    
    def calculate_score(self):
        """Puanı hesapla (otomatik puanlanan sorular için)."""
        if self.total_questions > 0:
            percentage = (self.correct_answers / self.total_questions) * 100
            self.score = round(percentage, 2)
            self.is_passed = self.score >= self.exam.passing_score
        return self.score

    def recalculate_score_from_answers(self):
        """Açık uçlu dahil tüm cevaplardan puanı yeniden hesapla (hoca puanladıktan sonra)."""
        from decimal import Decimal
        questions = self.exam.questions.all()
        total_possible = sum(q.points for q in questions)
        if total_possible <= 0:
            return self.score
        earned = Decimal('0')
        for sa in self.student_answers.select_related('question').all():
            q = sa.question
            if q.question_type == Question.QuestionType.OPEN_ENDED:
                earned += (sa.points_given or Decimal('0'))
            else:
                if sa.is_correct:
                    earned += q.points
        self.score = round(float(earned / total_possible * 100), 2)
        self.is_passed = float(self.score) >= self.exam.passing_score
        self.save(update_fields=['score', 'is_passed'])
        return self.score


class StudentAnswer(models.Model):
    """Öğrencinin verdiği cevaplar"""
    exam_result = models.ForeignKey(ExamResult, verbose_name=_('Sınav Sonucu'), on_delete=models.CASCADE, related_name='student_answers')
    question = models.ForeignKey(Question, verbose_name=_('Soru'), on_delete=models.CASCADE)
    selected_answer = models.ForeignKey(Answer, verbose_name=_('Seçilen Cevap'), on_delete=models.CASCADE, null=True, blank=True)
    text_answer = models.TextField(_('Yazılı cevap (boşluk doldurma / açık uçlu)'), blank=True)
    is_correct = models.BooleanField(_('Doğru mu?'), default=False)
    points_given = models.DecimalField(
        _('Verilen puan (açık uçlu)'),
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_('Açık uçlu sorularda hocanın verdiği puan (0 ile soru puanı arası).')
    )
    answered_at = models.DateTimeField(_('Cevaplama Zamanı'), auto_now_add=True)
    
    class Meta:
        verbose_name = _('Öğrenci Cevabı')
        verbose_name_plural = _('Öğrenci Cevapları')
        unique_together = ('exam_result', 'question')
        indexes = [
            models.Index(fields=['exam_result', 'question']),
        ]
    
    def __str__(self):
        return f"{self.exam_result.student.get_full_name()} - {self.question} - {'Doğru' if self.is_correct else 'Yanlış'}"


class Assignment(models.Model):
    """Ödev: Hoca oluşturur; ders bazlı veya kişi bazlı (bölüm/sınıf seçimi)."""
    course = models.ForeignKey(
        Course,
        verbose_name=_('Ders'),
        on_delete=models.CASCADE,
        related_name='assignments',
        null=True,
        blank=True,
        help_text=_('Boş bırakılırsa ödev bölüm/sınıf seçimi ile kişilere verilir.')
    )
    title = models.CharField(_('Ödev Başlığı'), max_length=200)
    description = models.TextField(_('Açıklama'), blank=True, help_text=_('Ödev hakkında detaylı açıklama'))
    start_date = models.DateTimeField(_('Başlangıç Tarihi'), help_text=_('Ödev ne zaman açılacak'))
    end_date = models.DateTimeField(_('Bitiş Tarihi'), help_text=_('Teslim son tarih ve saat'))
    max_file_count = models.PositiveSmallIntegerField(
        _('Maksimum dosya sayısı'),
        default=5,
        help_text=_('Öğrencinin yükleyebileceği en fazla dosya sayısı')
    )
    allowed_extensions = models.CharField(
        _('İzin verilen dosya türleri'),
        max_length=128,
        default='.pdf,.doc,.docx',
        help_text=_('Virgülle ayrılmış uzantılar, örn: .pdf,.doc,.docx')
    )
    max_file_size_mb = models.PositiveIntegerField(
        _('Dosya başına max boyut (MB)'),
        default=10,
        help_text=_('Her bir dosya için maksimum boyut (MB)')
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('Oluşturan'),
        on_delete=models.CASCADE,
        related_name='created_assignments'
    )
    created_at = models.DateTimeField(_('Oluşturulma'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Güncellenme'), auto_now=True)
    # Kişi bazlı ödev: hangi bölüm/sınıflara verildi (course null iken kullanılır)
    target_departments = models.JSONField(
        _('Hedef bölümler'),
        default=list,
        blank=True,
        help_text=_('Bölüm adları listesi; boş ise tüm bölümler.')
    )
    target_grades = models.JSONField(
        _('Hedef sınıflar'),
        default=list,
        blank=True,
        help_text=_('Sınıf numaraları listesi (1-6); boş ise tüm sınıflar.')
    )

    class Meta:
        verbose_name = _('Ödev')
        verbose_name_plural = _('Ödevler')
        ordering = ['-end_date', '-created_at']
        indexes = [
            models.Index(fields=['course']),
            models.Index(fields=['start_date', 'end_date']),
        ]

    def __str__(self):
        if self.course_id:
            return f"{self.title} ({self.course.name})"
        return f"{self.title} (Kişi bazlı)"

    def get_allowed_extensions_list(self):
        """İzin verilen uzantıları liste olarak döner."""
        if not self.allowed_extensions:
            return []
        return [x.strip().lower() for x in self.allowed_extensions.split(',') if x.strip()]

    @property
    def allowed_extensions_accept(self):
        """HTML file input accept değeri (noktalı, virgülle ayrılmış)."""
        parts = self.get_allowed_extensions_list()
        return ','.join(ext if ext.startswith('.') else f'.{ext}' for ext in parts) if parts else ''

    def max_file_size_bytes(self):
        return self.max_file_size_mb * 1024 * 1024


class AssignmentAnnouncement(models.Model):
    """Ödev duyurusu: akademisyenin bölüm/sınıf hedef kitleye gönderdiği duyuru (kayıt + bildirim)."""
    title = models.CharField(_('Başlık'), max_length=200, blank=True)
    message = models.TextField(_('Mesaj'))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('Oluşturan'),
        on_delete=models.CASCADE,
        related_name='created_assignment_announcements'
    )
    target_departments = models.JSONField(
        _('Hedef bölümler'),
        default=list,
        blank=True,
        help_text=_('Duyurunun gittiği bölüm adları listesi.')
    )
    target_grades = models.JSONField(
        _('Hedef sınıflar'),
        default=list,
        blank=True,
        help_text=_('Hedef sınıf numaraları (1-6).')
    )
    created_at = models.DateTimeField(_('Oluşturulma'), auto_now_add=True)

    class Meta:
        verbose_name = _('Ödev duyurusu')
        verbose_name_plural = _('Ödev duyuruları')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['created_by']),
        ]

    def __str__(self):
        return (self.title or self.message[:50] or '-') + f' ({self.created_at.strftime("%d.%m.%Y")})'


class AssignmentMaterial(models.Model):
    """Ödeve hocanın eklediği materyal (PDF, döküman vb.)."""
    assignment = models.ForeignKey(
        Assignment,
        verbose_name=_('Ödev'),
        on_delete=models.CASCADE,
        related_name='materials'
    )
    title = models.CharField(_('Başlık'), max_length=200, blank=True)
    file = models.FileField(_('Dosya'), upload_to='assignment_materials/%Y/%m/%d/')
    uploaded_at = models.DateTimeField(_('Yüklenme'), auto_now_add=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('Yükleyen'),
        on_delete=models.CASCADE,
        related_name='uploaded_assignment_materials'
    )

    class Meta:
        verbose_name = _('Ödev Materyali')
        verbose_name_plural = _('Ödev Materyalleri')
        ordering = ['uploaded_at']

    def __str__(self):
        return self.title or self.file.name


class AssignmentMaterialDownload(models.Model):
    """Ödev materyali indirme kaydı: öğrenci/hoca materyali indirdiğinde loglanır."""
    material = models.ForeignKey(
        AssignmentMaterial,
        verbose_name=_('Materyal'),
        on_delete=models.CASCADE,
        related_name='download_logs'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('İndiren'),
        on_delete=models.CASCADE,
        related_name='assignment_material_downloads'
    )
    downloaded_at = models.DateTimeField(_('İndirme tarihi'), auto_now_add=True)
    ip_address = models.CharField(_('IP adresi'), max_length=45, blank=True)
    user_agent = models.CharField(_('Tarayıcı/Cihaz'), max_length=500, blank=True)

    class Meta:
        verbose_name = _('Ödev materyali indirme kaydı')
        verbose_name_plural = _('Ödev materyali indirme kayıtları')
        ordering = ['-downloaded_at']
        indexes = [
            models.Index(fields=['material']),
            models.Index(fields=['user', 'material']),
        ]


class AssignmentSubmission(models.Model):
    """Öğrencinin bir ödeve teslimi."""
    class Status(models.TextChoices):
        DRAFT = 'draft', _('Taslak')
        SUBMITTED = 'submitted', _('Teslim edildi')

    assignment = models.ForeignKey(
        Assignment,
        verbose_name=_('Ödev'),
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('Öğrenci'),
        on_delete=models.CASCADE,
        related_name='assignment_submissions'
    )
    status = models.CharField(_('Durum'), max_length=16, choices=Status.choices, default=Status.DRAFT)
    submitted_at = models.DateTimeField(_('Teslim tarihi'), null=True, blank=True)
    created_at = models.DateTimeField(_('Oluşturulma'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Güncellenme'), auto_now=True)

    class Meta:
        verbose_name = _('Ödev Teslimi')
        verbose_name_plural = _('Ödev Teslimleri')
        unique_together = ('assignment', 'student')
        ordering = ['-submitted_at', '-updated_at']
        indexes = [
            models.Index(fields=['assignment', 'student']),
        ]

    def __str__(self):
        return f"{self.student.get_full_name()} - {self.assignment.title}"


class AssignmentSubmissionFile(models.Model):
    """Öğrencinin teslim ettiği dosya."""
    submission = models.ForeignKey(
        AssignmentSubmission,
        verbose_name=_('Teslim'),
        on_delete=models.CASCADE,
        related_name='files'
    )
    file = models.FileField(_('Dosya'), upload_to='assignment_submissions/%Y/%m/%d/')
    uploaded_at = models.DateTimeField(_('Yüklenme'), auto_now_add=True)

    class Meta:
        verbose_name = _('Teslim dosyası')
        verbose_name_plural = _('Teslim dosyaları')
        ordering = ['uploaded_at']

    def __str__(self):
        return self.file.name


# Create your models here.

