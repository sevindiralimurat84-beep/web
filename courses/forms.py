from django import forms
from .models import Course, CourseMaterial
from .file_validators import validate_file_extension, validate_file_size, validate_file_content


class CourseCreateForm(forms.ModelForm):
    """Ders oluşturma formu"""
    
    # Bölüm seçenekleri (StudentProfileForm'dan alındı)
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
    
    
    name = forms.CharField(
        label='Ders Adı',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    course_date = forms.DateField(
        label='Ders Tarihi',
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    schedule = forms.CharField(
        label='Ders Saati',
        max_length=128,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Örn: 11.00-12.00'})
    )
    allowed_faculty = forms.ChoiceField(
        label='Fakülte',
        choices=Course.Faculty.choices,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    allowed_department = forms.ChoiceField(
        label='Bölüm',
        choices=[],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    allowed_grade = forms.ChoiceField(
        label='Sınıf',
        choices=[(1, '1. Sınıf'), (2, '2. Sınıf'), (3, '3. Sınıf'), (4, '4. Sınıf')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Fakülte seçimine göre bölüm listesini filtrelemek için
        faculty_value = (self.instance and self.instance.allowed_faculty) or self.data.get('allowed_faculty')
        if faculty_value in self.FACULTY_TO_DEPARTMENTS:
            dept_choices = [(v, v) for v, _ in self.FACULTY_TO_DEPARTMENTS[faculty_value]]
            self.fields['allowed_department'].choices = dept_choices
    
    def clean_allowed_grade(self):
        """Grade değerini integer'a çevir"""
        grade = self.cleaned_data.get('allowed_grade')
        if grade:
            return int(grade)
        return None
    
    class Meta:
        model = Course
        fields = ('name', 'course_date', 'schedule', 'allowed_faculty', 'allowed_department', 'allowed_grade')


class CourseMaterialForm(forms.ModelForm):
    """Ders materyali yükleme formu"""
    
    class Meta:
        model = CourseMaterial
        fields = ('title', 'material_type', 'file', 'description')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Örn: Ders 1 - Giriş, Bölüm 2 - Temel Kavramlar'}),
            'material_type': forms.Select(attrs={'class': 'form-select'}),
            'file': forms.FileInput(attrs={'class': 'form-control', 'accept': 'video/*,.pdf'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Materyalin içeriği, konusu veya açıklamasını buraya yazabilirsiniz...'}),
        }
        labels = {
            'title': 'Materyal Başlığı',
            'material_type': 'Materyal Türü',
            'file': 'Dosya',
            'description': 'Materyal İçeriği / Açıklama',
        }
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if not file:
            return file
        
        material_type = self.cleaned_data.get('material_type')
        
        # Güvenlik validatörlerini kullan
        try:
            validate_file_extension(file, material_type)
            validate_file_size(file, material_type)
            validate_file_content(file)
        except Exception as e:
            raise forms.ValidationError(str(e))
        
        return file

