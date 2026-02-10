# Yönetim paneli için Course/CurriculumCourse formları (django.contrib.admin bağımlılığı yok)
from django import forms
from .models import Course, CurriculumCourse
from .forms import CourseCreateForm


def _all_department_choices():
    """Tüm fakülte/bölüm listesinden tek liste (panel dropdown, veri kaybı yok)."""
    choices = [('', '---------')]
    seen = set()
    for dept_list in CourseCreateForm.FACULTY_TO_DEPARTMENTS.values():
        for d_val, d_label in dept_list:
            if d_val and d_val not in seen:
                seen.add(d_val)
                choices.append((d_val, d_label))
    return choices


class CourseAdminForm(forms.ModelForm):
    """Yönetim paneli: Fakülte/bölüm ve sınıf dropdown (mevcut veriler geçerli kalır)."""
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
    """Yönetim paneli: Müfredat dersi bölüm/sınıf dropdown."""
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
