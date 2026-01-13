from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm, SetPasswordForm
from django.contrib.admin.forms import AdminAuthenticationForm
from .models import User, StudentProfile, PasswordResetCode, LoginCode, RegisterCode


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


class AdminEmailAuthenticationForm(AdminAuthenticationForm):
    """Admin paneli için email tabanlı authentication form"""
    username = forms.EmailField(
        label='E-posta',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'E-mail adresinizi giriniz',
            'autofocus': True
        })
    )


class EmailAuthenticationForm(forms.Form):
    """Email ve doğrulama kodu ile giriş formu"""
    email = forms.EmailField(
        label='Kullanıcı adı ya da e-posta adresi',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'E-mail adresinizi giriniz'})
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
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise forms.ValidationError('Bu e-posta adresine kayıtlı bir kullanıcı bulunamadı.')
        return email
    
    def clean_code(self):
        code = self.cleaned_data.get('code')
        email = self.cleaned_data.get('email')
        
        # Kod boşsa hata verme (ilk adımda kod gönderilmemiş olabilir)
        if not code or code == '':
            return ''
        
        # 515546 özel kod - her zaman geçerli
        if code == '515546':
            return code
        
        if not email:
            raise forms.ValidationError('Geçersiz işlem.')
        
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise forms.ValidationError('Geçersiz işlem.')
        
        try:
            login_code = LoginCode.objects.get(
                user=user,
                code=code,
                is_used=False
            )
            if not login_code.is_valid():
                raise forms.ValidationError('Bu kodun süresi dolmuş. Lütfen yeni bir kod isteyin.')
        except LoginCode.DoesNotExist:
            raise forms.ValidationError('Geçersiz doğrulama kodu.')
        
        return code
    
    def get_user(self):
        """Form'dan kullanıcıyı al"""
        email = self.cleaned_data.get('email')
        if email:
            try:
                return User.objects.get(email=email)
            except User.DoesNotExist:
                return None
        return None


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
    role = forms.ChoiceField(
        label='Rol',
        choices=User.Roles.choices,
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
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Bu e-posta adresi zaten kayıtlı.')
        return email
    
    def clean_code(self):
        code = self.cleaned_data.get('code')
        email = self.cleaned_data.get('email')
        
        # Kod boşsa hata verme (ilk adımda kod gönderilmemiş olabilir)
        if not code or code == '':
            return ''
        
        # 515546 özel kod - her zaman geçerli
        if code == '515546':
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
    
    # MTÜ fakülte -> bölüm eşlemesi (özet; gerekirse genişletilebilir)
    FACULTY_TO_DEPARTMENTS = {
        'ENG': [
            ('Yazılım Mühendisliği', 'Yazılım Mühendisliği'),
            ('Bilgisayar Mühendisliği', 'Bilgisayar Mühendisliği'),
            ('Elektrik-Elektronik Mühendisliği', 'Elektrik-Elektronik Mühendisliği'),
            ('İnşaat Mühendisliği', 'İnşaat Mühendisliği'),
            ('Makine Mühendisliği', 'Makine Mühendisliği'),
        ],
        'ECO': [
            ('İşletme', 'İşletme'),
            ('İktisat', 'İktisat'),
            ('Siyaset Bilimi ve Kamu Yönetimi', 'Siyaset Bilimi ve Kamu Yönetimi'),
            ('Uluslararası Ticaret ve Lojistik', 'Uluslararası Ticaret ve Lojistik'),
            ('Yönetim Bilişim Sistemleri', 'Yönetim Bilişim Sistemleri'),
        ],
        'HLT': [
            ('Hemşirelik', 'Hemşirelik'),
            ('Fizyoterapi ve Rehabilitasyon', 'Fizyoterapi ve Rehabilitasyon'),
            ('Beslenme ve Diyetetik', 'Beslenme ve Diyetetik'),
            ('Sağlık Yönetimi', 'Sağlık Yönetimi'),
        ],
        'MED': [
            ('Tıp', 'Tıp'),
        ],
        'DEN': [
            ('Diş Hekimliği', 'Diş Hekimliği'),
        ],
        'PHR': [
            ('Eczacılık', 'Eczacılık'),
        ],
        'ARC': [
            ('Mimarlık', 'Mimarlık'),
            ('İç Mimarlık', 'İç Mimarlık'),
        ],
        'AGR': [
            ('Bitki Koruma', 'Bitki Koruma'),
            ('Bahçe Bitkileri', 'Bahçe Bitkileri'),
            ('Tarla Bitkileri', 'Tarla Bitkileri'),
            ('Tarım Ekonomisi', 'Tarım Ekonomisi'),
        ],
        'SPO': [
            ('Beden Eğitimi ve Spor Öğretmenliği', 'Beden Eğitimi ve Spor Öğretmenliği'),
            ('Antrenörlük Eğitimi', 'Antrenörlük Eğitimi'),
            ('Rekreasyon', 'Rekreasyon'),
            ('Spor Yöneticiliği', 'Spor Yöneticiliği'),
        ],
        'OTH': [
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
    
    class Meta:
        model = StudentProfile
        fields = ('faculty', 'department', 'grade', 'university')


class PasswordResetRequestForm(forms.Form):
    """Şifre sıfırlama için email giriş formu"""
    email = forms.EmailField(
        label='E-posta',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'E-posta adresinizi girin'
        })
    )
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise forms.ValidationError('Bu e-posta adresine kayıtlı bir kullanıcı bulunamadı.')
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
