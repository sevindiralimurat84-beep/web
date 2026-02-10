from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.utils import timezone
import secrets


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError('E-posta zorunludur')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', User.Roles.TEACHER)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser için is_staff=True olmalı')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser için is_superuser=True olmalı')
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    class Roles(models.TextChoices):
        GUEST_STUDENT = 'guest', _('Misafir Öğrenci')
        STUDENT = 'student', _('Öğrenci')
        TEACHER = 'teacher', _('Akademisyen')

    username = None
    email = models.EmailField(_('E-posta adresi'), unique=True)
    role = models.CharField(_('Rol'), max_length=16, choices=Roles.choices, default=Roles.STUDENT)

    first_name = models.CharField(_('Ad'), max_length=150)
    last_name = models.CharField(_('Soyad'), max_length=150)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        indexes = [
            models.Index(fields=['role']),
        ]

    def __str__(self) -> str:
        return f"{self.get_full_name()} ({self.get_role_display()})"


class StudentProfile(models.Model):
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

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    faculty = models.CharField(_('Fakülte'), max_length=8, choices=Faculty.choices, blank=True)
    department = models.CharField(_('Bölüm'), max_length=128, blank=True)
    grade = models.PositiveSmallIntegerField(_('Sınıf'), null=True, blank=True)
    university = models.CharField(_('Üniversite'), max_length=255, blank=True, help_text=_('Misafir öğrenciler için geldiği üniversite'))
    is_completed = models.BooleanField(_('Profil Tamamlandı mı?'), default=False)

    def __str__(self) -> str:
        return f"{self.user.get_full_name()} - {self.get_faculty_display() or '-'}"
    class Meta:
        verbose_name = _('Öğrenci Profili')
        verbose_name_plural = _('Öğrenci Profilleri')


class PasswordResetCode(models.Model):
    """Şifre sıfırlama için doğrulama kodu modeli"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reset_codes')
    code = models.CharField(_('Doğrulama Kodu'), max_length=6, unique=True)
    created_at = models.DateTimeField(_('Oluşturulma Tarihi'), auto_now_add=True)
    expires_at = models.DateTimeField(_('Son Geçerlilik Tarihi'))
    is_used = models.BooleanField(_('Kullanıldı mı?'), default=False)
    
    class Meta:
        verbose_name = _('Şifre Sıfırlama Kodu')
        verbose_name_plural = _('Şifre Sıfırlama Kodları')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['expires_at', 'is_used']),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.code}"
    
    @classmethod
    def generate_code(cls, user):
        """Yeni bir doğrulama kodu oluştur"""
        # Eski kodları temizle
        cls.objects.filter(user=user, is_used=False).update(is_used=True)
        
        # 6 haneli rastgele kod oluştur
        code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        
        # 1 saat geçerlilik süresi
        from datetime import timedelta
        expires_at = timezone.now() + timedelta(hours=1)
        
        reset_code = cls.objects.create(
            user=user,
            code=code,
            expires_at=expires_at
        )
        return reset_code
    
    def is_valid(self):
        """Kodun geçerli olup olmadığını kontrol et"""
        if self.is_used:
            return False
        if timezone.now() > self.expires_at:
            return False
        return True


class LoginCode(models.Model):
    """Giriş için doğrulama kodu modeli"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='login_codes', verbose_name=_('Kullanıcı'))
    code = models.CharField(_('Doğrulama Kodu'), max_length=6, unique=True)
    created_at = models.DateTimeField(_('Oluşturulma Tarihi'), auto_now_add=True)
    expires_at = models.DateTimeField(_('Son Geçerlilik Tarihi'))
    is_used = models.BooleanField(_('Kullanıldı mı?'), default=False)
    
    class Meta:
        verbose_name = _('Giriş Kodu')
        verbose_name_plural = _('Giriş Kodları')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['expires_at', 'is_used']),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.code}"
    
    @classmethod
    def generate_code(cls, user):
        """Yeni bir giriş doğrulama kodu oluştur"""
        # Eski kodları temizle
        cls.objects.filter(user=user, is_used=False).update(is_used=True)
        
        # 6 haneli rastgele kod oluştur
        code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        
        # 1 saat geçerlilik süresi
        from datetime import timedelta
        expires_at = timezone.now() + timedelta(hours=1)
        
        login_code = cls.objects.create(
            user=user,
            code=code,
            expires_at=expires_at
        )
        return login_code
    
    def is_valid(self):
        """Kodun geçerli olup olmadığını kontrol et"""
        if self.is_used:
            return False
        if timezone.now() > self.expires_at:
            return False
        return True


class RegisterCode(models.Model):
    """Kayıt için doğrulama kodu modeli"""
    email = models.EmailField(_('E-posta Adresi'), max_length=255)
    code = models.CharField(_('Doğrulama Kodu'), max_length=6, unique=True)
    created_at = models.DateTimeField(_('Oluşturulma Tarihi'), auto_now_add=True)
    expires_at = models.DateTimeField(_('Son Geçerlilik Tarihi'))
    is_used = models.BooleanField(_('Kullanıldı mı?'), default=False)
    
    class Meta:
        verbose_name = _('Kayıt Kodu')
        verbose_name_plural = _('Kayıt Kodları')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['expires_at', 'is_used']),
        ]

    def __str__(self):
        return f"{self.email} - {self.code}"
    
    @classmethod
    def generate_code(cls, email):
        """Yeni bir kayıt doğrulama kodu oluştur"""
        # Eski kodları temizle
        cls.objects.filter(email=email, is_used=False).update(is_used=True)
        
        # 6 haneli rastgele kod oluştur
        code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        
        # 1 saat geçerlilik süresi
        from datetime import timedelta
        expires_at = timezone.now() + timedelta(hours=1)
        
        register_code = cls.objects.create(
            email=email,
            code=code,
            expires_at=expires_at
        )
        return register_code
    
    def is_valid(self):
        """Kodun geçerli olup olmadığını kontrol et"""
        if self.is_used:
            return False
        if timezone.now() > self.expires_at:
            return False
        return True
