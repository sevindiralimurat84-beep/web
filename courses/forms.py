from django import forms
from .models import Course, CourseMaterial, Semester, CurriculumCourse
from .file_validators import validate_file_extension, validate_file_size, validate_file_content


class CourseCreateForm(forms.ModelForm):
    """Ders oluşturma formu"""
    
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
            ('Biyosistem Mühendisliği', 'Biyosistem Mühendisliği'),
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
    
    
    semester = forms.ModelChoiceField(
        queryset=Semester.objects.all().order_by('-academic_year', 'period'),
        label='Dönem',
        required=True,
        empty_label='Dönem seçiniz',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_semester'}),
        error_messages={'required': 'Dönem seçiniz.', 'invalid_choice': 'Geçerli bir dönem seçiniz.'}
    )
    curriculum_course = forms.ModelChoiceField(
        queryset=CurriculumCourse.objects.all().order_by('name'),
        label='Ders Adı (Müfredattan)',
        required=False,
        empty_label='Önce dönem, fakülte, bölüm ve sınıf seçin',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_curriculum_course'})
    )
    name = forms.CharField(
        label='Ders Adı (müfredatta yoksa)',
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'id': 'id_name', 'placeholder': 'Müfredattan seçmezseniz buraya yazın'}),
        help_text='Müfredattan ders seçmezseniz doldurun.'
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
        widget=forms.Select(attrs={'class': 'form-select'}),
        error_messages={'required': 'Bölüm seçiniz.', 'invalid_choice': 'Geçerli bir bölüm seçiniz.'}
    )
    allowed_grade = forms.ChoiceField(
        label='Sınıf',
        choices=[(1, '1. Sınıf'), (2, '2. Sınıf'), (3, '3. Sınıf'), (4, '4. Sınıf')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    meet_link = forms.URLField(
        label='Canlı ders linki (isteğe bağlı)',
        required=False,
        widget=forms.URLInput(attrs={
            'class': 'form-control',
            'placeholder': 'https://... (Google Meet, toplantı uygulaması vb.)',
        }),
        help_text='Girilirse ders başlatıldığında bu link kullanılır; boş bırakılırsa Google Meet ile otomatik link oluşturulur.',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Fakülte seçimine göre bölüm listesini filtrelemek için (boş seçenek her zaman olsun)
        faculty_value = (self.instance and self.instance.allowed_faculty) or (self.data.get('allowed_faculty') if self.data else None)
        dept_choices = [('', '---------')]
        if faculty_value in self.FACULTY_TO_DEPARTMENTS:
            dept_choices += [(v, v) for v, _ in self.FACULTY_TO_DEPARTMENTS[faculty_value]]
        self.fields['allowed_department'].choices = dept_choices
    
    def clean_allowed_grade(self):
        """Grade değerini integer'a çevir"""
        grade = self.cleaned_data.get('allowed_grade')
        if grade:
            return int(grade)
        return None
    
    def clean(self):
        """Form validasyonu - müfredat/name uyumu ve çakışma kontrolü"""
        cleaned_data = super().clean()
        # Müfredat dersi seçildiyse ve name boşsa (disabled alan POST'ta gelmez), name'i müfredattan al
        curriculum_course = cleaned_data.get('curriculum_course')
        name = (cleaned_data.get('name') or '').strip()
        if curriculum_course and not name:
            cleaned_data['name'] = curriculum_course.name
        elif not name and not curriculum_course:
            self.add_error('name', 'Ders adı giriniz veya müfredattan ders seçiniz.')
            return cleaned_data
        course_date = cleaned_data.get('course_date')
        schedule = cleaned_data.get('schedule')
        
        # Eğer tarih veya saat yoksa çakışma kontrolü yapma
        if not course_date or not schedule:
            return cleaned_data
        
        # Teacher bilgisini form'dan al: admin'de cleaned_data, view'da self.teacher, düzenlemede instance
        teacher = cleaned_data.get('teacher') or getattr(self, 'teacher', None)
        if not teacher and self.instance and self.instance.pk:
            teacher = self.instance.teacher

        # Teacher yoksa kontrol yapma (view'da set edilecek)
        if not teacher:
            return cleaned_data
        
        # Schedule'dan saat bilgisini parse et
        import re
        from datetime import time
        from django.utils import timezone
        
        # Saat aralığını bul (örn: "10:00-12:00" veya "10:00 - 12:00")
        time_pattern = r'(\d{1,2})[.:](\d{2})\s*-\s*(\d{1,2})[.:](\d{2})'
        match = re.search(time_pattern, schedule)
        
        if not match:
            # Saat formatı bulunamazsa çakışma kontrolü yapma
            return cleaned_data
        
        start_hour = int(match.group(1))
        start_minute = int(match.group(2))
        end_hour = int(match.group(3))
        end_minute = int(match.group(4))
        
        start_time = time(start_hour, start_minute)
        end_time = time(end_hour, end_minute)
        
        # Aynı akademisyenin aynı gün ve saatte başka dersi var mı kontrol et
        conflicting_courses = Course.objects.filter(
            teacher=teacher,
            course_date=course_date
        )
        
        # Eğer ders düzenleniyorsa (update), kendisini hariç tut
        if self.instance and self.instance.pk:
            conflicting_courses = conflicting_courses.exclude(pk=self.instance.pk)
        
        # Çakışan dersleri bul
        for existing_course in conflicting_courses:
            if not existing_course.schedule:
                continue
            
            # Mevcut dersin saat aralığını parse et
            existing_match = re.search(time_pattern, existing_course.schedule)
            if not existing_match:
                continue
            
            existing_start_hour = int(existing_match.group(1))
            existing_start_minute = int(existing_match.group(2))
            existing_end_hour = int(existing_match.group(3))
            existing_end_minute = int(existing_match.group(4))
            
            existing_start_time = time(existing_start_hour, existing_start_minute)
            existing_end_time = time(existing_end_hour, existing_end_minute)
            
            # Çakışma kontrolü: İki saat aralığı çakışıyor mu?
            # Çakışma durumları:
            # 1. Yeni ders mevcut dersin içinde başlıyor
            # 2. Yeni ders mevcut dersin içinde bitiyor
            # 3. Yeni ders mevcut dersi tamamen kapsıyor
            # 4. Mevcut ders yeni dersin içinde başlıyor veya bitiyor
            if (start_time < existing_end_time and end_time > existing_start_time):
                # Çakışma var!
                date_str = course_date.strftime('%d.%m.%Y')
                schedule_str = existing_course.schedule
                course_name = existing_course.name
                course_code = existing_course.code
                
                raise forms.ValidationError(
                    f'🚫 Çakışma Tespit Edildi! '
                    f'Aynı gün ve saatte zaten bir dersiniz bulunmaktadır. '
                    f'📅 Tarih: {date_str}, ⏰ Saat: {schedule_str}, '
                    f'📚 Ders: {course_name} (Kod: {course_code}). '
                    f'Lütfen farklı bir tarih veya saat seçiniz.'
                )
        
        return cleaned_data
    
    class Meta:
        model = Course
        # teacher: admin'de çakışma kontrolü için; akademisyen panelinde view tarafından gizlenir
        fields = ('semester', 'curriculum_course', 'name', 'course_date', 'schedule', 'allowed_faculty', 'allowed_department', 'allowed_grade', 'meet_link', 'teacher')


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


def _get_teacher_queryset():
    from accounts.models import User
    return User.objects.filter(role=User.Roles.TEACHER).order_by('first_name', 'last_name', 'email')


class BulkCourseCreateForm(forms.Form):
    """Toplu ders oluşturma formu (CSV/Excel). Admin ve akademisyen kullanır."""
    semester = forms.ModelChoiceField(
        queryset=Semester.objects.all().order_by('-academic_year', 'period'),
        label='Dönem',
        required=True,
        empty_label='Dönem seçiniz',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    default_teacher = forms.ModelChoiceField(
        queryset=_get_teacher_queryset(),
        label='Varsayılan akademisyen',
        required=False,
        empty_label='Akademisyen seçiniz',
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text='Dosyada akademisyen belirtilmezse bu akademisyen kullanılır. Akademisyen girişinde tüm dersler size atanır.'
    )
    file = forms.FileField(
        label='Dosya (CSV veya Excel)',
        required=True,
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.csv,.xlsx,.xls'}),
        help_text='CSV veya Excel (.xlsx). Sütunlar: Ders Adı, Fakülte, Bölüm, Sınıf; opsiyonel: Akademisyen Email, Tarih, Saat.'
    )

    def clean_file(self):
        data = self.cleaned_data.get('file')
        if not data:
            return data
        name = (data.name or '').lower()
        if not (name.endswith('.csv') or name.endswith('.xlsx') or name.endswith('.xls')):
            raise forms.ValidationError('Sadece CSV veya Excel (.xlsx, .xls) dosyaları kabul edilir.')
        if data.size > 5 * 1024 * 1024:  # 5MB
            raise forms.ValidationError('Dosya boyutu 5 MB\'dan küçük olmalıdır.')
        return data