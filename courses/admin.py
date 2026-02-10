# courses/admin.py
from django import forms
from django.contrib import admin
from django.utils.html import format_html
from .models import Course, Enrollment, CourseMaterial, Semester, CurriculumCourse, CurriculumSchedule
from .forms import CourseCreateForm


def _all_department_choices():
    """Tüm fakülte/bölüm listesinden tek liste (admin ve panel dropdown, veri kaybı yok)."""
    choices = [('', '---------')]
    seen = set()
    for dept_list in CourseCreateForm.FACULTY_TO_DEPARTMENTS.values():
        for d_val, d_label in dept_list:
            if d_val and d_val not in seen:
                seen.add(d_val)
                choices.append((d_val, d_label))
    return choices


class CourseAdminForm(forms.ModelForm):
    """Admin: Fakülte model'den, bölüm ve sınıf dropdown (mevcut veriler geçerli kalır)."""
    class Meta:
        model = Course
        fields = '__all__'

    allowed_department = forms.ChoiceField(
        label=Course._meta.get_field('allowed_department').verbose_name,
        choices=[],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    allowed_grade = forms.TypedChoiceField(
        label=Course._meta.get_field('allowed_grade').verbose_name,
        choices=[(i, f'{i}. Sınıf') for i in range(1, 7)],
        coerce=int,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['allowed_department'].choices = _all_department_choices()
        if self.instance and self.instance.pk and self.instance.allowed_department:
            if not any(c[0] == self.instance.allowed_department for c in self.fields['allowed_department'].choices if c[0]):
                self.fields['allowed_department'].choices = [('', '---------'), (self.instance.allowed_department, self.instance.allowed_department)] + [c for c in self.fields['allowed_department'].choices if c[0] and c[0] != self.instance.allowed_department]


class CurriculumCourseAdminForm(forms.ModelForm):
    """Admin: Müfredat dersi bölüm/sınıf dropdown."""
    class Meta:
        model = CurriculumCourse
        fields = '__all__'

    department = forms.ChoiceField(
        label=CurriculumCourse._meta.get_field('department').verbose_name,
        choices=[],
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    grade = forms.TypedChoiceField(
        label=CurriculumCourse._meta.get_field('grade').verbose_name,
        choices=[(i, f'{i}. Sınıf') for i in range(1, 7)],
        coerce=int,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['department'].choices = _all_department_choices()
        if self.instance and self.instance.pk and self.instance.department:
            if not any(c[0] == self.instance.department for c in self.fields['department'].choices if c[0]):
                self.fields['department'].choices = [('', '---------'), (self.instance.department, self.instance.department)] + [c for c in self.fields['department'].choices if c[0] and c[0] != self.instance.department]


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    form = CourseAdminForm
    list_display = (
        'id',
        'name',
        'code',
        'teacher',
        'course_date',
        'schedule',
        'meet_link_short',
        'is_live',
        'is_finished',
    )
    list_filter = ('is_live', 'is_finished', 'course_date', 'allowed_faculty')
    search_fields = ('name', 'code', 'teacher__email', 'teacher__first_name', 'teacher__last_name')
    readonly_fields = ('id', 'code')
    list_display_links = ('id', 'name')

    def meet_link_short(self, obj):
        if obj.meet_link:
            return format_html(
                '<a href="{}" target="_blank" rel="noopener">Link</a>',
                obj.meet_link
            )
        return '—'

    meet_link_short.short_description = 'Canlı ders linki'

    def get_fieldsets(self, request, obj=None):
        # Ders bilgileri: ID (sadece düzenlemede) + isteğe bağlı canlı ders linki
        if obj and obj.pk:
            ders_bilgileri_fields = ('id', 'meet_link')
        else:
            ders_bilgileri_fields = ('meet_link',)

        return (
            (
                'Ders bilgileri',
                {
                    'fields': ders_bilgileri_fields,
                    'description': (
                        'Ders ID: Kayıt kimliği. '
                        'Canlı ders linki (isteğe bağlı): Buraya link girilirse ders başlatıldığında bu link kullanılır; '
                        'boş bırakılırsa Google Meet ile otomatik link oluşturulur.'
                    ),
                },
            ),
            (
                None,
                {
                    'fields': (
                        'name',
                        'code',
                        'teacher',
                        'semester',
                        'curriculum_course',
                        'course_date',
                        'schedule',
                        'allowed_faculty',
                        'allowed_department',
                        'allowed_grade',
                    ),
                },
            ),
            (
                'Durum',
                {
                    'fields': ('is_live', 'is_finished', 'google_event_id', 'note'),
                },
            ),
        )


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('course', 'student', 'status', 'enrolled_at')
    list_filter = ('status',)
    search_fields = ('course__name', 'student__email')


@admin.register(CourseMaterial)
class CourseMaterialAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'material_type', 'uploaded_by')
    list_filter = ('material_type',)


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ('academic_year', 'period')


@admin.register(CurriculumCourse)
class CurriculumCourseAdmin(admin.ModelAdmin):
    form = CurriculumCourseAdminForm
    list_display = ('name', 'code', 'semester', 'faculty', 'department', 'grade')


@admin.register(CurriculumSchedule)
class CurriculumScheduleAdmin(admin.ModelAdmin):
    list_display = ('curriculum_course', 'day_of_week', 'start_time', 'end_time')
