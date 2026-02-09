# courses/admin.py
from django.contrib import admin
from django.utils.html import format_html
from .models import Course, Enrollment, CourseMaterial, Semester, CurriculumCourse, CurriculumSchedule


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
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
    list_display = ('name', 'code', 'semester', 'faculty', 'department', 'grade')


@admin.register(CurriculumSchedule)
class CurriculumScheduleAdmin(admin.ModelAdmin):
    list_display = ('curriculum_course', 'day_of_week', 'start_time', 'end_time')
