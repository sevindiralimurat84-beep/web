import os
from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm, SetPasswordForm
from .models import User, StudentProfile, PasswordResetCode, LoginCode, RegisterCode


class PanelUserForm(forms.ModelForm):
    """Yönetim paneli kullanıcı formu: alan bazlı doğrulama (e-posta tekil, zorunlu alanlar)."""
    class Meta:
        model = User
        exclude = ('password', 'last_login', 'date_joined')

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if not email:
            return email
        email = User.objects.normalize_email(email)
        qs = User.objects.filter(email__iexact=email)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('Bu e-posta adresi zaten kayıtlı.')
        return email


class AdminUserCreationForm(forms.ModelForm):
    """Admin paneli için şifre alanları olmayan kullanıcı oluşturma formu"""
    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', 'role')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'email' in self.fields:
            self.fields['email'].widget.attrs['autofocus'] = True
    
    def save(self, commit=True):
        user = super().save(commit=False)
        # Şifre admin.py'deki save_model'de oluşturulacak
        if commit:
            user.save()
        return user


class UserProfileForm(forms.ModelForm):
    """Kullanıcı bilgileri güncelleme formu (öğretmenler için)"""
    email = forms.EmailField(
        label='E-posta',
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    first_name = forms.CharField(
        label='Ad',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    last_name = forms.CharField(
        label='Soyad',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    
    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name')


class AdminEmailAuthenticationForm(AuthenticationForm):
    """Yönetim paneli için email tabanlı authentication form (Django admin bağımsız)"""
    username = forms.EmailField(
        label='E-posta',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'E-mail adresinizi giriniz',
            'autofocus': True
        })
    )


class EmailAuthenticationForm(forms.Form):
    """Email ve şifre ile giriş formu"""
    email = forms.EmailField(
        label='Kullanıcı adı ya da e-posta adresi',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'E-mail adresinizi giriniz'})
    )
    password = forms.CharField(
        label='Şifre',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Şifrenizi giriniz'
        })
    )
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise forms.ValidationError('Bu e-posta adresine kayıtlı bir kullanıcı bulunamadı.')
        return email
    
    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        password = cleaned_data.get('password')
        
        if email and password:
            from django.contrib.auth import authenticate
            user = authenticate(request=None, username=email, password=password)
            if user is None:
                raise forms.ValidationError('E-posta adresi veya şifre hatalı.')
            cleaned_data['user'] = user
        
        return cleaned_data
    
    def get_user(self):
        """Form'dan kullanıcıyı al"""
        return self.cleaned_data.get('user')


class RegisterForm(forms.Form):
    """Email ve doğrulama kodu ile kayıt formu"""
    email = forms.EmailField(
        label='E-posta',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'E-mail adresinizi giriniz'})
    )
    first_name = forms.CharField(
        label='Ad',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Adınızı giriniz'})
    )
    last_name = forms.CharField(
        label='Soyad',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Soyadınızı giriniz'})
    )
    ROLE_CHOICES = (
        (User.Roles.STUDENT, User.Roles.STUDENT.label),
        (User.Roles.GUEST_STUDENT, User.Roles.GUEST_STUDENT.label),
    )
    role = forms.ChoiceField(
        label='Rol',
        choices=ROLE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    code = forms.CharField(
        label='Doğrulama Kodu',
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '6 haneli doğrulama kodunu giriniz',
            'maxlength': '6',
            'pattern': '[0-9]{6}'
        }),
        required=False
    )
    password = forms.CharField(
        label='Şifre',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Şifrenizi belirleyiniz'
        }),
        required=False,
        min_length=8,
        help_text='Şifreniz en az 8 karakter olmalıdır.'
    )
    password_confirm = forms.CharField(
        label='Şifre (Tekrar)',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Şifrenizi tekrar giriniz'
        }),
        required=False
    )
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Bu e-posta adresi zaten kayıtlı.')
        return email

    def clean_role(self):
        role = self.cleaned_data.get('role')
        # Güvenlik: akademisyen rolü sadece admin tarafından atanabilir
        if role == User.Roles.TEACHER:
            raise forms.ValidationError('Akademisyen hesabı sadece yönetici tarafından oluşturulabilir.')
        return role
    
    def clean_code(self):
        code = self.cleaned_data.get('code')
        email = self.cleaned_data.get('email')
        
        # Kod boşsa hata verme (ilk adımda kod gönderilmemiş olabilir)
        if not code or code == '':
            return ''
        
        # 515546 özel kod - DEBUG (geliştirme) veya ALLOW_BYPASS_CODE=true iken geçerli
        if code == '515546' and (settings.DEBUG or os.environ.get('ALLOW_BYPASS_CODE', '').lower() == 'true'):
            return code

        if not email:
            raise forms.ValidationError('Geçersiz işlem.')
        
        try:
            register_code = RegisterCode.objects.get(
                email=email,
                code=code,
                is_used=False
            )
            if not register_code.is_valid():
                raise forms.ValidationError('Bu kodun süresi dolmuş. Lütfen yeni bir kod isteyin.')
        except RegisterCode.DoesNotExist:
            raise forms.ValidationError('Geçersiz doğrulama kodu.')
        
        return code
    
class StudentProfileForm(forms.ModelForm):
    # Sınıf seçenekleri
    GRADE_CHOICES = [
        ('', '---'),
        (1, '1. Sınıf'),
        (2, '2. Sınıf'),
        (3, '3. Sınıf'),
        (4, '4. Sınıf'),
    ]
    
    grade = forms.ChoiceField(
        label='Sınıf',
        choices=GRADE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    # Malatya Turgut Özal Üniversitesi fakülte -> bölüm eşlemesi (Güncel ve Tam Liste)
    FACULTY_TO_DEPARTMENTS = {
        'ENG': [  # Mühendislik ve Doğa Bilimleri Fakültesi
            ('Bilgisayar Mühendisliği', 'Bilgisayar Mühendisliği'),
            ('Yazılım Mühendisliği', 'Yazılım Mühendisliği'),
            ('Elektrik-Elektronik Mühendisliği', 'Elektrik-Elektronik Mühendisliği'),
            ('İnşaat Mühendisliği', 'İnşaat Mühendisliği'),
            ('Endüstri Mühendisliği', 'Endüstri Mühendisliği'),
            ('Makine Mühendisliği', 'Makine Mühendisliği'),
            ('Kimya Mühendisliği', 'Kimya Mühendisliği'),
            ('Gıda Mühendisliği', 'Gıda Mühendisliği'),
            ('Biyomühendislik', 'Biyomühendislik'),
            ('Matematik', 'Matematik'),
            ('Fizik', 'Fizik'),
            ('Kimya', 'Kimya'),
            ('Biyoloji', 'Biyoloji'),
        ],
        'HLT': [  # Sağlık Bilimleri Fakültesi
            ('Acil Yardım ve Afet Yönetimi', 'Acil Yardım ve Afet Yönetimi'),
            ('Beslenme ve Diyetetik', 'Beslenme ve Diyetetik'),
            ('Ebelik', 'Ebelik'),
            ('Egzersiz ve Spor Bilimleri', 'Egzersiz ve Spor Bilimleri'),
            ('Hemşirelik', 'Hemşirelik'),
            ('Sosyal Hizmet', 'Sosyal Hizmet'),
            ('Fizyoterapi ve Rehabilitasyon', 'Fizyoterapi ve Rehabilitasyon'),
            ('Çocuk Gelişimi', 'Çocuk Gelişimi'),
            ('Odyoloji', 'Odyoloji'),
            ('Dil ve Konuşma Terapisi', 'Dil ve Konuşma Terapisi'),
        ],
        'ART': [  # Sanat, Tasarım ve Mimarlık Fakültesi
            ('Görsel İletişim Tasarımı', 'Görsel İletişim Tasarımı'),
            ('Radyo, Televizyon ve Sinema', 'Radyo, Televizyon ve Sinema'),
            ('İç Mimarlık', 'İç Mimarlık'),
            ('Mimarlık', 'Mimarlık'),
            ('Endüstriyel Tasarım', 'Endüstriyel Tasarım'),
            ('Grafik Tasarım', 'Grafik Tasarım'),
            ('Moda Tasarımı', 'Moda Tasarımı'),
        ],
        'SOC': [  # Sosyal ve Beşeri Bilimler Fakültesi
            ('İngilizce Mütercim ve Tercümanlık', 'İngilizce Mütercim ve Tercümanlık'),
            ('Kültür Varlıklarını Koruma ve Onarım', 'Kültür Varlıklarını Koruma ve Onarım'),
            ('Muhasebe ve Finans Yönetimi', 'Muhasebe ve Finans Yönetimi'),
            ('Psikoloji', 'Psikoloji'),
            ('Siyaset Bilimi ve Kamu Yönetimi', 'Siyaset Bilimi ve Kamu Yönetimi'),
            ('Sosyoloji', 'Sosyoloji'),
            ('Tarih', 'Tarih'),
            ('Turizm İşletmeciliği', 'Turizm İşletmeciliği'),
            ('Türk Dili ve Edebiyatı', 'Türk Dili ve Edebiyatı'),
            ('Uluslararası İşletme Yönetimi', 'Uluslararası İşletme Yönetimi'),
            ('Uluslararası Ticaret ve Finansman', 'Uluslararası Ticaret ve Finansman'),
            ('Yeni Medya ve İletişim', 'Yeni Medya ve İletişim'),
            ('Yönetim Bilişim Sistemleri', 'Yönetim Bilişim Sistemleri'),
            ('İşletme', 'İşletme'),
            ('İktisat', 'İktisat'),
            ('Halkla İlişkiler ve Tanıtım', 'Halkla İlişkiler ve Tanıtım'),
            ('Reklamcılık', 'Reklamcılık'),
            ('Coğrafya', 'Coğrafya'),
            ('Felsefe', 'Felsefe'),
        ],
        'AGR': [  # Ziraat Fakültesi
            ('Tarım Ekonomisi', 'Tarım Ekonomisi'),
            ('Tarla Bitkileri', 'Tarla Bitkileri'),
            ('Su Ürünleri Mühendisliği', 'Su Ürünleri Mühendisliği'),
            ('Zootekni', 'Zootekni'),
            ('Bitki Koruma', 'Bitki Koruma'),
            ('Toprak Bilimi ve Bitki Besleme', 'Toprak Bilimi ve Bitki Besleme'),
            ('Bahçe Bitkileri', 'Bahçe Bitkileri'),
            ('Tarımsal Biyoteknoloji', 'Tarımsal Biyoteknoloji'),
        ],
        'AVI': [  # Sivil Havacılık Yüksekokulu
            ('Havacılık Yönetimi', 'Havacılık Yönetimi'),
            ('Pilotaj', 'Pilotaj'),
            ('Uçak Gövde Motor Bakım', 'Uçak Gövde Motor Bakım'),
            ('Sivil Hava Ulaştırma İşletmeciliği', 'Sivil Hava Ulaştırma İşletmeciliği'),
        ],
        'MED': [  # Tıp Fakültesi
            ('Tıp', 'Tıp'),
        ],
        'OTH': [  # Diğer
            ('Diğer', 'Diğer'),
        ],
    }

    department = forms.ChoiceField(
        label='Bölüm', 
        choices=[('','---')], 
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    university = forms.CharField(
        label='Üniversite',
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Geldiğiniz üniversite adını giriniz'
        }),
        help_text='Misafir öğrenciler için zorunludur'
    )

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        # Mevcut değeri seçeneklerde varsa ayarla
        if self.instance and self.instance.grade:
            self.fields['grade'].initial = str(self.instance.grade)
        
        # Misafir öğrenci kontrolü
        is_guest = user and getattr(user, 'role', None) == User.Roles.GUEST_STUDENT
        
        # Misafir öğrenci için üniversite zorunlu, diğer alanlar opsiyonel
        if is_guest:
            self.fields['university'].required = True
            for field_name in ('faculty', 'department', 'grade'):
                self.fields[field_name].widget.attrs['disabled'] = True
                self.fields[field_name].required = False
        else:
            # Normal öğrenci için üniversite gizle
            self.fields['university'].widget = forms.HiddenInput()
            # Öğrenci olmayanların seçim yapması engellenir
            if user and getattr(user, 'role', None) != User.Roles.STUDENT:
                for field_name in ('faculty', 'department', 'grade'):
                    self.fields[field_name].widget.attrs['disabled'] = True
                    self.fields[field_name].required = False
        
        # Fakülte seçimine göre bölüm listesini filtrelemek için (sunucu tarafı)
        faculty_value = (self.instance and self.instance.faculty) or (self.data.get('faculty') if self.data else None)
        if faculty_value and faculty_value in self.FACULTY_TO_DEPARTMENTS:
            dept_choices = [('','---')] + [(v, v) for v,_ in self.FACULTY_TO_DEPARTMENTS[faculty_value]]
            self.fields['department'].choices = dept_choices
        else:
            # Fakülte seçilmemişse tüm bölümleri göster
            all_depts = [('','---')] + [(d, d) for lst in self.FACULTY_TO_DEPARTMENTS.values() for d,_ in lst]
            self.fields['department'].choices = all_depts
        
        # Mevcut bölüm değerini koru
        if self.instance and self.instance.department:
            self.fields['department'].initial = self.instance.department

    def clean_grade(self):
        """Grade değerini integer'a çevir"""
        grade = self.cleaned_data.get('grade')
        if grade:
            return int(grade)
        return None
    
    def clean_department(self):
        """Bölüm değerini temizle ve kaydet"""
        department = self.cleaned_data.get('department')
        # Boş string yerine None döndür
        if not department or department == '':
            return ''
        return department
    
    is_completed = forms.BooleanField(
        label='Profil Tamamlandı mı?',
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    class Meta:
        model = StudentProfile
        fields = ('faculty', 'department', 'grade', 'university', 'is_completed')


class PasswordResetRequestForm(forms.Form):
    """Şifre sıfırlama için email giriş formu. Kayıtlı olmayan e-posta da kabul edilir (aynı mesaj gösterilir)."""
    email = forms.EmailField(
        label='E-posta',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'E-posta adresinizi girin'
        })
    )
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            email = User.objects.normalize_email(email)
        return email


class PasswordResetCodeForm(forms.Form):
    """Doğrulama kodu giriş formu"""
    code = forms.CharField(
        label='Doğrulama Kodu',
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '6 haneli kodu girin',
            'maxlength': '6',
            'pattern': '[0-9]{6}'
        })
    )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def clean_code(self):
        code = self.cleaned_data.get('code')
        if not self.user:
            raise forms.ValidationError('Geçersiz işlem.')

        # 515546 özel kod - DEBUG (geliştirme) veya ALLOW_BYPASS_CODE=true iken geçerli
        if code == '515546' and (settings.DEBUG or os.environ.get('ALLOW_BYPASS_CODE', '').lower() == 'true'):
            return code

        try:
            reset_code = PasswordResetCode.objects.get(
                user=self.user,
                code=code,
                is_used=False
            )
            if not reset_code.is_valid():
                raise forms.ValidationError('Bu kodun süresi dolmuş. Lütfen yeni bir kod isteyin.')
        except PasswordResetCode.DoesNotExist:
            raise forms.ValidationError('Geçersiz doğrulama kodu.')
        
        return code


class PasswordResetForm(SetPasswordForm):
    """Yeni şifre belirleme formu"""
    new_password1 = forms.CharField(
        label='Yeni Şifre',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        help_text='Şifreniz en az 8 karakter olmalıdır.'
    )
    new_password2 = forms.CharField(
        label='Yeni Şifre (Tekrar)',
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
