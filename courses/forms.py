from django import forms
from .models import Course, CourseMaterial, Semester, CurriculumCourse, Assignment, AssignmentMaterial
from .file_validators import validate_file_extension, validate_file_size, validate_file_content


class CourseCreateForm(forms.ModelForm):
    """Ders oluşturma formu"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.schedule:
            import re
            from datetime import time
            m = re.search(r'(\d{1,2})[.:](\d{2})\s*-\s*(\d{1,2})[.:](\d{2})', self.instance.schedule.strip())
            if m:
                self.initial.setdefault('schedule_start', time(int(m.group(1)), int(m.group(2))))
                self.initial.setdefault('schedule_end', time(int(m.group(3)), int(m.group(4))))

    # Malatya Turgut Özal Üniversitesi fakülte/yüksekokul -> bölüm eşlemesi (Güncel liste)
    FACULTY_TO_DEPARTMENTS = {
        'ENG': [  # Mühendislik ve Doğa Bilimleri Fakültesi
            ('Bilgisayar Mühendisliği', 'Bilgisayar Mühendisliği'),
            ('Biyomühendislik', 'Biyomühendislik'),
            ('Elektrik Elektronik Mühendisliği', 'Elektrik Elektronik Mühendisliği'),
            ('İnşaat Mühendisliği', 'İnşaat Mühendisliği'),
            ('Yazılım Mühendisliği', 'Yazılım Mühendisliği'),
        ],
        'HLT': [  # Sağlık Bilimleri Fakültesi
            ('Acil Yardım ve Afet Yönetimi', 'Acil Yardım ve Afet Yönetimi'),
            ('Beslenme ve Diyetetik', 'Beslenme ve Diyetetik'),
            ('Ebelik', 'Ebelik'),
            ('Egzersiz ve Spor Bilimleri', 'Egzersiz ve Spor Bilimleri'),
            ('Hemşirelik', 'Hemşirelik'),
            ('Sosyal Hizmet', 'Sosyal Hizmet'),
        ],
        'ART': [  # Sanat Tasarım ve Mimarlık Fakültesi
            ('Görsel İletişim Tasarımı', 'Görsel İletişim Tasarımı'),
            ('İç Mimarlık', 'İç Mimarlık'),
            ('Müzik', 'Müzik'),
            ('Radyo, Televizyon ve Sinema', 'Radyo, Televizyon ve Sinema'),
            ('Resim', 'Resim'),
            ('Sahne Sanatları', 'Sahne Sanatları'),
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
        ],
        'AGR': [  # Ziraat Fakültesi
            ('Bahçe Bitkileri', 'Bahçe Bitkileri'),
            ('Bitki Koruma', 'Bitki Koruma'),
            ('Biyosistem Mühendisliği', 'Biyosistem Mühendisliği'),
            ('Su Ürünleri Mühendisliği', 'Su Ürünleri Mühendisliği'),
            ('Tarla Bitkileri', 'Tarla Bitkileri'),
            ('Tarım Ekonomisi', 'Tarım Ekonomisi'),
            ('Toprak Bilimi ve Bitki Besleme', 'Toprak Bilimi ve Bitki Besleme'),
            ('Zootekni', 'Zootekni'),
        ],
        'AVI': [  # Sivil Havacılık Yüksekokulu (max 2. sınıf)
            ('Havacılık Yönetimi', 'Havacılık Yönetimi'),
        ],
        'MED': [  # Tıp Fakültesi (max 6. sınıf)
            ('Tıp', 'Tıp'),
        ],
        'OTH': [  # Diğer
            ('Diğer', 'Diğer'),
        ],
        'SHM': [  # Sağlık Hizmetleri Meslek Yüksekokulu
            ('İstatistik', 'İstatistik'),
            ('Tıbbi Hizmetler ve Teknikler', 'Tıbbi Hizmetler ve Teknikler'),
            ('Çocuk Bakımı ve Gençlik Hizmetleri', 'Çocuk Bakımı ve Gençlik Hizmetleri'),
        ],
        'YMY': [  # Yeşilyurt Meslek Yüksekokulu
            ('Elektrik ve Enerji', 'Elektrik ve Enerji'),
            ('Elektronik ve Otomasyon', 'Elektronik ve Otomasyon'),
            ('Malzeme ve Malzeme İşleme Teknolojileri', 'Malzeme ve Malzeme İşleme Teknolojileri'),
            ('Motorlu Araçlar ve Ulaştırma Teknolojileri', 'Motorlu Araçlar ve Ulaştırma Teknolojileri'),
            ('Tasarım', 'Tasarım'),
            ('Tekstil, Giyim, Ayakkabı ve Deri', 'Tekstil, Giyim, Ayakkabı ve Deri'),
        ],
        'AMY': [  # Akçadağ Meslek Yüksekokulu
            ('Bilgisayar Teknolojileri', 'Bilgisayar Teknolojileri'),
            ('Bitkisel ve Hayvansal Üretim', 'Bitkisel ve Hayvansal Üretim'),
            ('Ulaştırma Hizmetleri', 'Ulaştırma Hizmetleri'),
            ('Veterinerlik', 'Veterinerlik'),
            ('Yönetim ve Organizasyon', 'Yönetim ve Organizasyon'),
        ],
        'ARY': [  # Arapgir Meslek Yüksekokulu
            ('Bilgisayar Teknolojileri', 'Bilgisayar Teknolojileri'),
            ('Büro Hizmetleri ve Sekreterlik', 'Büro Hizmetleri ve Sekreterlik'),
            ('Elektrik ve Enerji', 'Elektrik ve Enerji'),
            ('Elektronik ve Otomasyon', 'Elektronik ve Otomasyon'),
            ('Finans-Bankacılık ve Sigortacılık', 'Finans-Bankacılık ve Sigortacılık'),
            ('Mimarlık ve Şehir Planlama', 'Mimarlık ve Şehir Planlama'),
            ('Motorlu Araçlar ve Ulaştırma Teknolojileri', 'Motorlu Araçlar ve Ulaştırma Teknolojileri'),
            ('Muhasebe ve Vergi', 'Muhasebe ve Vergi'),
        ],
        'BMY': [  # Battalgazi Meslek Yüksekokulu
            ('Bitkisel ve Hayvansal Üretim', 'Bitkisel ve Hayvansal Üretim'),
            ('Görsel İşitsel Teknikler ve Medya Yapımcılığı', 'Görsel İşitsel Teknikler ve Medya Yapımcılığı'),
            ('Kültür Bitkileri', 'Kültür Bitkileri'),
            ('Park ve Bahçe Bitkileri', 'Park ve Bahçe Bitkileri'),
            ('Yönetim ve Organizasyon', 'Yönetim ve Organizasyon'),
        ],
        'DBI': [  # Darende Bekir Ilıcak Meslek Yüksekokulu
            ('Gıda İşleme', 'Gıda İşleme'),
            ('Mimarlık ve Şehir Planlama', 'Mimarlık ve Şehir Planlama'),
            ('Tıbbi Hizmetler ve Teknikler', 'Tıbbi Hizmetler ve Teknikler'),
        ],
        'DVK': [  # Doğanşehir Vahap Küçük Meslek Yüksekokulu
            ('Büro Hizmetleri ve Sekreterlik', 'Büro Hizmetleri ve Sekreterlik'),
            ('Dış Ticaret', 'Dış Ticaret'),
            ('Mülkiyet Koruma ve Güvenlik', 'Mülkiyet Koruma ve Güvenlik'),
        ],
        'HES': [  # Hekimhan Mehmet Emin Sungur Meslek Yüksekokulu
            ('İnşaat', 'İnşaat'),
            ('Madencilik ve Maden Çıkarma', 'Madencilik ve Maden Çıkarma'),
            ('Mülkiyet Koruma ve Güvenlik', 'Mülkiyet Koruma ve Güvenlik'),
            ('Tasarım', 'Tasarım'),
        ],
        'IYB': [  # İşletme ve Yönetim Bilimleri Fakültesi
            ('Muhasebe ve Finans Yönetimi', 'Muhasebe ve Finans Yönetimi'),
            ('Turizm İşletmeciliği', 'Turizm İşletmeciliği'),
            ('Uluslararası İşletme Yönetimi', 'Uluslararası İşletme Yönetimi'),
            ('Uluslararası Ticaret ve Finansman', 'Uluslararası Ticaret ve Finansman'),
            ('Yönetim Bilişim Sistemleri', 'Yönetim Bilişim Sistemleri'),
        ],
        'KTO': [  # Kale Turizm ve Otel İşletmeciliği Meslek Yüksekokulu
            ('Otel, Lokanta ve İkram Hizmetleri', 'Otel, Lokanta ve İkram Hizmetleri'),
            ('Seyahat, Turizm ve Eğlence Hizmetleri', 'Seyahat, Turizm ve Eğlence Hizmetleri'),
        ],
        'LEE': [  # Lisansüstü Eğitim Enstitüsü
            ('Anatomi Ana Bilim Dalı', 'Anatomi Ana Bilim Dalı'),
            ('Bahçe Bitkileri Ana Bilim Dalı', 'Bahçe Bitkileri Ana Bilim Dalı'),
            ('Bilgisayar Mühendisliği Ana Bilim Dalı', 'Bilgisayar Mühendisliği Ana Bilim Dalı'),
            ('Bitki Koruma Ana Bilim Dalı', 'Bitki Koruma Ana Bilim Dalı'),
            ('Biyoloji Ana Bilim Dalı', 'Biyoloji Ana Bilim Dalı'),
            ('Biyomühendislik Ana Bilim Dalı', 'Biyomühendislik Ana Bilim Dalı'),
            ('Cerrahi Hastalıklar Hemşireliği Ana Bilim Dalı', 'Cerrahi Hastalıklar Hemşireliği Ana Bilim Dalı'),
            ('Disiplinlerarası Biyomedikal Mühendisliği Ana Bilim Dalı', 'Disiplinlerarası Biyomedikal Mühendisliği Ana Bilim Dalı'),
            ('Disiplinlerarası Enformatik Ana Bilim Dalı', 'Disiplinlerarası Enformatik Ana Bilim Dalı'),
            ('Disiplinlerarası İletişim Bilimleri Ana Bilim Dalı', 'Disiplinlerarası İletişim Bilimleri Ana Bilim Dalı'),
            ('Disiplinlerarası Tarım Danışmanlığı Ana Bilim Dalı', 'Disiplinlerarası Tarım Danışmanlığı Ana Bilim Dalı'),
            ('Egzersiz ve Spor Bilimleri Ana Bilim Dalı', 'Egzersiz ve Spor Bilimleri Ana Bilim Dalı'),
            ('Elektrik Elektronik Mühendisliği Ana Bilim Dalı', 'Elektrik Elektronik Mühendisliği Ana Bilim Dalı'),
            ('Finansal Ekonometri Ana Bilim Dalı', 'Finansal Ekonometri Ana Bilim Dalı'),
            ('Fizik Ana Bilim Dalı', 'Fizik Ana Bilim Dalı'),
            ('Fizyoloji Ana Bilim Dalı', 'Fizyoloji Ana Bilim Dalı'),
            ('Halk Sağlığı Ana Bilim Dalı', 'Halk Sağlığı Ana Bilim Dalı'),
            ('İç Hastalıkları Hemşireliği Ana Bilim Dalı', 'İç Hastalıkları Hemşireliği Ana Bilim Dalı'),
            ('İşletme Ana Bilim Dalı', 'İşletme Ana Bilim Dalı'),
            ('Kimya Ana Bilim Dalı', 'Kimya Ana Bilim Dalı'),
            ('Makine Mühendisliği Ana Bilim Dalı', 'Makine Mühendisliği Ana Bilim Dalı'),
            ('Muhasebe ve Finansman Ana Bilim Dalı', 'Muhasebe ve Finansman Ana Bilim Dalı'),
            ('Müzik Ana Bilim Dalı', 'Müzik Ana Bilim Dalı'),
            ('Siyaset Bilimi ve Kamu Yönetimi Ana Bilim Dalı', 'Siyaset Bilimi ve Kamu Yönetimi Ana Bilim Dalı'),
            ('Su Ürünleri Ana Bilim Dalı', 'Su Ürünleri Ana Bilim Dalı'),
            ('Tarih Ana Bilim Dalı', 'Tarih Ana Bilim Dalı'),
            ('Tarım Ekonomisi Ana Bilim Dalı', 'Tarım Ekonomisi Ana Bilim Dalı'),
            ('Tarımsal Biyoteknoloji Ana Bilim Dalı', 'Tarımsal Biyoteknoloji Ana Bilim Dalı'),
            ('Turizm İşletmeciliği Ana Bilim Dalı', 'Turizm İşletmeciliği Ana Bilim Dalı'),
            ('Tıbbi Biyokimya Ana Bilim Dalı', 'Tıbbi Biyokimya Ana Bilim Dalı'),
            ('Tıbbi Biyoloji Ana Bilim Dalı', 'Tıbbi Biyoloji Ana Bilim Dalı'),
            ('Tıbbi Mikrobiyoloji Ana Bilim Dalı', 'Tıbbi Mikrobiyoloji Ana Bilim Dalı'),
            ('Uluslararası Ticaret ve Finansman Ana Bilim Dalı', 'Uluslararası Ticaret ve Finansman Ana Bilim Dalı'),
            ('Yazılım Mühendisliği Ana Bilim Dalı', 'Yazılım Mühendisliği Ana Bilim Dalı'),
            ('Zootekni Ana Bilim Dalı', 'Zootekni Ana Bilim Dalı'),
            ('Bilgisayar Mühendisliği', 'Bilgisayar Mühendisliği'),
        ],
        'REK': [  # Rektörlük
            ('Rektörlük', 'Rektörlük'),
        ],
    }
    # Fakülte/yüksekokula göre maksimum sınıf: Meslek Yüksekokulu 2, Tıp 6, diğer 4, Rektörlük 1, Lisansüstü 2
    FACULTY_MAX_GRADE = {
        'ENG': 4, 'HLT': 4, 'ART': 4, 'SOC': 4, 'AGR': 4, 'IYB': 4,
        'AVI': 2, 'MED': 6, 'OTH': 4,
        'SHM': 2, 'YMY': 2, 'AMY': 2, 'ARY': 2, 'BMY': 2, 'DBI': 2, 'DVK': 2, 'HES': 2, 'KTO': 2,
        'LEE': 2, 'REK': 1,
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
        widget=forms.HiddenInput(attrs={'id': 'id_schedule_hidden'})
    )
    schedule_start = forms.TimeField(
        label='Başlangıç saati',
        required=False,
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'})
    )
    schedule_end = forms.TimeField(
        label='Bitiş saati',
        required=False,
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'})
    )
    allowed_faculty = forms.ChoiceField(
        label='Fakülte',
        choices=Course.Faculty.choices,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    allowed_department = forms.ChoiceField(
        label='Bölüm',
        choices=[],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        error_messages={'invalid_choice': 'Geçerli bir bölüm seçiniz.'}
    )
    allowed_grade = forms.ChoiceField(
        label='Sınıf',
        choices=[],  # __init__ içinde fakülteye göre doldurulur (max 1-2 MYO, 1-6 Tıp, 1-4 diğer)
        required=False,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_allowed_grade'})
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

    def _grade_choices(self, faculty_value):
        max_grade = self.FACULTY_MAX_GRADE.get(faculty_value, 4)
        return [(i, f'{i}. Sınıf') for i in range(1, max_grade + 1)]

    def __init__(self, *args, **kwargs):
        self._form_user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        faculty_value = (self.instance and self.instance.allowed_faculty) or (self.data.get('allowed_faculty') if self.data else None)

        # Akademisyene atanan bölümlere göre fakülte/bölüm filtreleme (veri kaybı olmasın: mevcut değer her zaman listede kalsın)
        responsible = set()
        if self._form_user and getattr(self._form_user, 'role', None) == 'teacher':
            rd = getattr(self._form_user, 'responsible_departments', None)
            if rd:
                responsible = set(rd)

        if responsible:
            # Sadece atanmış bölümlerin bulunduğu fakülteler
            allowed_faculty_codes = []
            for fac_code, dept_list in self.FACULTY_TO_DEPARTMENTS.items():
                if any((d[0] in responsible) for d in dept_list):
                    allowed_faculty_codes.append(fac_code)
            faculty_choices = [(c, l) for c, l in Course.Faculty.choices if c in allowed_faculty_codes]
            # Mevcut kayıttaki fakülte listede yoksa ekle (veri kaybetme)
            if self.instance and self.instance.pk and self.instance.allowed_faculty:
                if self.instance.allowed_faculty not in allowed_faculty_codes:
                    faculty_choices.insert(0, (self.instance.allowed_faculty, dict(Course.Faculty.choices).get(self.instance.allowed_faculty, self.instance.allowed_faculty)))
            self.fields['allowed_faculty'].choices = faculty_choices

            # Bölüm: seçili fakülte içinde ve atanmış bölümler
            dept_choices = [('', '---------')]
            if faculty_value in self.FACULTY_TO_DEPARTMENTS:
                for v, _ in self.FACULTY_TO_DEPARTMENTS[faculty_value]:
                    if v in responsible:
                        dept_choices.append((v, v))
            # Mevcut kayıttaki bölüm listede yoksa ekle (veri kaybetme)
            if self.instance and self.instance.pk and self.instance.allowed_department:
                if not any(c[0] == self.instance.allowed_department for c in dept_choices if c[0]):
                    dept_choices.insert(1, (self.instance.allowed_department, self.instance.allowed_department))
            self.fields['allowed_department'].choices = dept_choices
        else:
            # Filtre yok: tüm fakülteler ve seçili fakülteye göre tüm bölümler
            dept_choices = [('', '---------')]
            if faculty_value in self.FACULTY_TO_DEPARTMENTS:
                dept_choices += [(v, v) for v, _ in self.FACULTY_TO_DEPARTMENTS[faculty_value]]
            self.fields['allowed_department'].choices = dept_choices

        self.fields['allowed_grade'].choices = self._grade_choices(faculty_value) if faculty_value else [(i, f'{i}. Sınıf') for i in range(1, 5)]
    
    def clean_allowed_grade(self):
        """Grade değerini integer'a çevir ve fakülte max sınıfına uygunluğunu kontrol et"""
        grade = self.cleaned_data.get('allowed_grade')
        if not grade:
            return None
        grade = int(grade)
        faculty_value = (self.instance and self.instance.allowed_faculty) or (self.data.get('allowed_faculty') if self.data else None)
        max_grade = self.FACULTY_MAX_GRADE.get(faculty_value, 4)
        if grade < 1 or grade > max_grade:
            self.add_error('allowed_grade', f'Bu fakülte/yüksekokul için sadece 1–{max_grade}. sınıf seçilebilir.')
            return grade
        return grade
    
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
        schedule_start = cleaned_data.get('schedule_start')
        schedule_end = cleaned_data.get('schedule_end')
        schedule = cleaned_data.get('schedule')
        # Time alanlarından schedule string oluştur
        if schedule_start and schedule_end:
            if schedule_start >= schedule_end:
                self.add_error('schedule_end', 'Bitiş saati başlangıç saatinden sonra olmalıdır.')
                return cleaned_data
            schedule = f'{schedule_start.strftime("%H:%M")}-{schedule_end.strftime("%H:%M")}'
            cleaned_data['schedule'] = schedule
        elif schedule_start or schedule_end:
            if not schedule_start:
                self.add_error('schedule_start', 'Başlangıç ve bitiş saatini birlikte seçiniz.')
            else:
                self.add_error('schedule_end', 'Başlangıç ve bitiş saatini birlikte seçiniz.')
            return cleaned_data
        if not schedule:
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
        fields = ('semester', 'curriculum_course', 'name', 'course_date', 'schedule', 'schedule_start', 'schedule_end', 'allowed_faculty', 'allowed_department', 'allowed_grade', 'meet_link', 'teacher')


class CourseMaterialForm(forms.ModelForm):
    """Ders materyali yükleme formu"""
    
    class Meta:
        model = CourseMaterial
        fields = ('title', 'material_type', 'file', 'description')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Örn: Ders 1 - Giriş, Bölüm 2 - Temel Kavramlar'}),
            'material_type': forms.Select(attrs={'class': 'form-select'}),
            'file': forms.FileInput(attrs={'class': 'form-control', 'accept': 'video/*,.pdf,.ppt,.pptx,.doc,.docx,.jpg,.jpeg,.png,.gif,.webp'}),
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


class CourseMaterialEditForm(forms.ModelForm):
    """Ders materyali düzenleme formu (dosya opsiyonel; boş bırakılırsa mevcut dosya kalır)."""
    class Meta:
        model = CourseMaterial
        fields = ('title', 'material_type', 'file', 'description')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Örn: Ders 1 - Giriş'}),
            'material_type': forms.Select(attrs={'class': 'form-select'}),
            'file': forms.FileInput(attrs={'class': 'form-control', 'accept': 'video/*,.pdf,.ppt,.pptx,.doc,.docx,.jpg,.jpeg,.png,.gif,.webp'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
        }
        labels = {
            'title': 'Materyal Başlığı',
            'material_type': 'Materyal Türü',
            'file': 'Yeni dosya (değiştirmek için)',
            'description': 'Materyal İçeriği / Açıklama',
        }
        help_texts = {
            'file': 'Boş bırakırsanız mevcut dosya aynen kalır.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['file'].required = False

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if not file:
            return file
        material_type = self.cleaned_data.get('material_type', self.instance.material_type if self.instance else None)
        if not material_type:
            return file
        try:
            validate_file_extension(file, material_type)
            validate_file_size(file, material_type)
            validate_file_content(file)
        except Exception as e:
            raise forms.ValidationError(str(e))
        return file

    def save(self, commit=True):
        material = super().save(commit=False)
        if not self.cleaned_data.get('file'):
            material.file = self.instance.file
        if commit:
            material.save()
        return material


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
        help_text='CSV veya Excel (.xlsx). Zorunlu: Ders Adı, Fakülte, Bölüm, Sınıf. Opsiyonel: Akademisyen Email, Tarih, Saat/Gün (ders saati). Tarih ve Saat sütunları varsa derslere eklenir.'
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


# ---------- Ödev (Assignment) formları ----------

# Ödev tesliminde izin verilen dosya türleri (dropdown için)
ASSIGNMENT_ALLOWED_EXTENSIONS_CHOICES = [
    ('.pdf', 'Sadece PDF'),
    ('.pdf,.doc,.docx', 'PDF ve Word (.doc, .docx)'),
    ('.pdf,.doc,.docx,.xls,.xlsx', 'PDF, Word ve Excel'),
    ('.pdf,.doc,.docx,.ppt,.pptx', 'PDF, Word ve PowerPoint'),
    ('.pdf,.doc,.docx,.txt', 'PDF, Word ve Metin'),
    ('.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt', 'Tümü (PDF, Word, Excel, PowerPoint, Metin)'),
]


class AssignmentForm(forms.ModelForm):
    """Ödev oluşturma/düzenleme formu."""
    allowed_extensions = forms.ChoiceField(
        label='İzin verilen dosya türleri',
        choices=ASSIGNMENT_ALLOWED_EXTENSIONS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
    )

    class Meta:
        model = Assignment
        fields = (
            'title', 'description',
            'start_date', 'end_date',
            'max_file_count', 'allowed_extensions', 'max_file_size_mb',
        )
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ödev başlığı'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Ödev hakkında açıklama, talimatlar...'}),
            'start_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'end_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'max_file_count': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 20}),
            'max_file_size_mb': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 100}),
        }
        labels = {
            'title': 'Ödev Başlığı',
            'description': 'Açıklama',
            'start_date': 'Başlangıç Tarihi',
            'end_date': 'Bitiş (Teslim son) Tarihi',
            'max_file_count': 'Öğrenci başına max dosya sayısı',
            'max_file_size_mb': 'Dosya başına max boyut (MB)',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Eski kayıtlarda dropdown'da olmayan değer varsa varsayılan seçili gelsin
        if self.instance and self.instance.pk and self.instance.allowed_extensions:
            current = self.instance.allowed_extensions.strip()
            if current not in [c[0] for c in ASSIGNMENT_ALLOWED_EXTENSIONS_CHOICES]:
                self.initial['allowed_extensions'] = '.pdf,.doc,.docx'

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_date')
        end = cleaned.get('end_date')
        if start and end and end <= start:
            self.add_error('end_date', 'Bitiş tarihi başlangıçtan sonra olmalıdır.')
        return cleaned


class AssignmentMaterialForm(forms.ModelForm):
    """Ödeve hocanın eklediği materyal."""
    class Meta:
        model = AssignmentMaterial
        fields = ('title', 'file')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Materyal başlığı (isteğe bağlı)'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
        }
        labels = {'title': 'Başlık', 'file': 'Dosya'}


# Öğrenci teslimi view içinde request.FILES.getlist('submission_files') ile alınıp assignment kısıtlarına göre doğrulanıyor; ayrı form sınıfı yok.