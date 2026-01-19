from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Semester, CurriculumCourse, CurriculumSchedule,
    Course, Enrollment, Notification, Attendance, CourseMaterial,
    Exam, Question, Answer, ExamResult, StudentAnswer
)
from .forms import CourseCreateForm


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    description = "Akademik dönemleri (Güz/Bahar) yönetin. Her dönem için ders ve müfredat sayılarını görüntüleyebilirsiniz."
    
    list_display = ('academic_year', 'period', 'course_count', 'curriculum_course_count')
    list_filter = ('academic_year', 'period')
    search_fields = ('academic_year',)
    ordering = ('-academic_year', 'period')
    list_per_page = 15
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def course_count(self, obj):
        count = obj.courses.count()
        if count > 0:
            return format_html('<strong style="color: #0ea6c6;">{}</strong>', count)
        return '-'
    course_count.short_description = 'Ders Sayısı'
    
    def curriculum_course_count(self, obj):
        count = obj.curriculum_courses.count()
        if count > 0:
            return format_html('<strong style="color: #28a745;">{}</strong>', count)
        return '-'
    curriculum_course_count.short_description = 'Müfredat Dersi'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.prefetch_related('courses', 'curriculum_courses')


@admin.register(CurriculumCourse)
class CurriculumCourseAdmin(admin.ModelAdmin):
    description = "Müfredat derslerini yönetin. Bu dersler, akademisyenlerin ders oluştururken seçebileceği müfredat dersleridir."
    
    list_display = ('name', 'code', 'get_faculty_display', 'department', 'grade', 'semester', 'course_count')
    list_filter = ('semester', 'faculty', 'grade', 'department')
    search_fields = ('name', 'code', 'department')
    raw_id_fields = ('semester',)
    list_per_page = 15
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def get_faculty_display(self, obj):
        return obj.get_faculty_display()
    get_faculty_display.short_description = 'Fakülte'
    
    def course_count(self, obj):
        count = obj.course_instances.count()
        if count > 0:
            return format_html('<strong style="color: #0ea6c6;">{}</strong>', count)
        return '-'
    course_count.short_description = 'Ders Sayısı'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('semester').prefetch_related('course_instances')


@admin.register(CurriculumSchedule)
class CurriculumScheduleAdmin(admin.ModelAdmin):
    description = "Müfredat derslerinin haftalık programını yönetin. Hangi gün ve saatlerde derslerin olduğunu belirleyin."
    
    list_display = ('curriculum_course', 'get_faculty_display', 'get_day_of_week_display', 'time_range', 'get_department')
    list_filter = ('day_of_week', 'curriculum_course__faculty', 'curriculum_course__semester')
    search_fields = ('curriculum_course__name', 'curriculum_course__department')
    raw_id_fields = ('curriculum_course',)
    list_per_page = 15
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def get_faculty_display(self, obj):
        return obj.curriculum_course.get_faculty_display()
    get_faculty_display.short_description = 'Fakülte'
    
    def get_department(self, obj):
        return obj.curriculum_course.department
    get_department.short_description = 'Bölüm'
    
    def time_range(self, obj):
        return format_html('{} - {}', obj.start_time.strftime('%H:%M'), obj.end_time.strftime('%H:%M'))
    time_range.short_description = 'Saat Aralığı'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('curriculum_course', 'curriculum_course__semester')


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    description = "Tüm dersleri yönetin. Ders oluşturma, düzenleme, canlı ders başlatma ve öğrenci kayıtlarını takip edebilirsiniz."
    
    list_display = ('name', 'code', 'teacher', 'semester', 'get_faculty_display', 'allowed_department', 'get_grade_display', 'course_date', 'schedule', 'is_live_badge', 'enrollment_count', 'attendance_count')
    search_fields = ('name', 'code', 'teacher__email', 'teacher__first_name', 'teacher__last_name', 'allowed_department', 'curriculum_course__name')
    list_filter = ('is_live', 'teacher', 'allowed_faculty', 'allowed_grade', 'semester', 'course_date')
    fieldsets = (
        ('Temel Bilgiler', {
            'fields': ('name', 'code', 'teacher', 'semester', 'curriculum_course')
        }),
        ('Ders Programı', {
            'fields': ('course_date', 'schedule')
        }),
        ('Sınıf Kısıtlamaları', {
            'fields': ('allowed_faculty', 'allowed_department', 'allowed_grade')
        }),
        ('Canlı Ders Bilgileri', {
            'fields': ('is_live', 'meet_link', 'google_event_id'),
            'classes': ('collapse',)
        }),
        ('Notlar', {
            'fields': ('note',),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ('code',)
    autocomplete_fields = ['teacher', 'curriculum_course']
    list_per_page = 15
    date_hierarchy = 'course_date'
    actions = None
    form = CourseCreateForm
    
    def get_form(self, request, obj=None, **kwargs):
        """Form'u al ve teacher bilgisini ekle"""
        form = super().get_form(request, obj, **kwargs)
        # Form instance'ına teacher bilgisini ekle
        if obj and obj.teacher:
            form.teacher = obj.teacher
        elif not obj:
            # Yeni ders oluşturulurken teacher bilgisi form'da olacak
            pass
        return form
    
    def save_model(self, request, obj, form, change):
        """Admin panelinde ders kaydedilirken çakışma kontrolü"""
        # Form'un clean metodunda çakışma kontrolü yapılıyor
        # Teacher bilgisini form'a ekle (clean metodunda kullanılacak)
        if not hasattr(form, 'teacher') or not form.teacher:
            form.teacher = obj.teacher
        super().save_model(request, obj, form, change)
    
    def get_faculty_display(self, obj):
        return obj.get_allowed_faculty_display()
    get_faculty_display.short_description = 'Fakülte'
    
    def get_grade_display(self, obj):
        return f"{obj.allowed_grade}. Sınıf"
    get_grade_display.short_description = 'Sınıf'
    
    def is_live_badge(self, obj):
        from courses.templatetags.date_filters import is_course_time_passed
        if is_course_time_passed(obj):
            return format_html(
                '<span style="background: #ffc107; color: #212529; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; font-weight: 600; display: inline-block; white-space: nowrap; line-height: 1.2;">⏰ Zamanı Geçti</span>'
            )
        elif obj.is_live:
            return format_html(
                '<span style="background: #28a745; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; font-weight: 600; display: inline-block; white-space: nowrap; line-height: 1.2;">🔴 Canlı</span>'
            )
        return format_html(
            '<span style="background: #6c757d; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Pasif</span>'
        )
    is_live_badge.short_description = 'Durum'
    
    def enrollment_count(self, obj):
        approved = obj.enrollments.filter(status='approved').count()
        pending = obj.enrollments.filter(status='pending').count()
        if pending > 0:
            return format_html(
                '<strong style="color: #0ea6c6;">{}</strong> / <span style="color: #ffc107;">{} bekliyor</span>',
                approved, pending
            )
        return format_html('<strong style="color: #0ea6c6;">{}</strong>', approved)
    enrollment_count.short_description = 'Kayıtlı Öğrenci'
    
    def attendance_count(self, obj):
        total = obj.attendances.count()
        present = obj.attendances.filter(status='present').count()
        if total > 0:
            percentage = (present / total * 100) if total > 0 else 0
            percentage_str = f"{percentage:.0f}"
            return format_html(
                '<span style="color: #28a745;">{}</span> / <span style="color: #6c757d;">{}</span> ({}%)',
                present, total, percentage_str
            )
        return format_html('<span style="color: #6c757d;">-</span>')
    attendance_count.short_description = 'Yoklama'
    
    def get_queryset(self, request):
        """Admin panelinde tüm dersleri göster"""
        qs = super().get_queryset(request)
        return qs.select_related('teacher', 'semester', 'curriculum_course').prefetch_related('enrollments', 'attendances')
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Teacher alanı için sadece teacher rolündeki kullanıcıları göster"""
        if db_field.name == "teacher":
            from accounts.models import User
            kwargs["queryset"] = User.objects.filter(role='teacher').order_by('first_name', 'last_name', 'email')
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    description = "Öğrenci ders kayıtlarını yönetin. Kayıt onaylama, reddetme ve bekleyen kayıtları görüntüleyebilirsiniz."
    
    list_display = ('user', 'course', 'get_teacher', 'get_faculty_display', 'status_badge', 'created_at')
    list_filter = ('status', 'created_at', 'course__allowed_faculty', 'course__allowed_grade')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'course__name', 'course__code', 'course__teacher__email')
    list_per_page = 15
    date_hierarchy = 'created_at'
    raw_id_fields = ('user', 'course')
    actions = None
    
    def get_teacher(self, obj):
        return obj.course.teacher.get_full_name() or obj.course.teacher.email
    get_teacher.short_description = 'Akademisyen'
    
    def get_faculty_display(self, obj):
        return obj.course.get_allowed_faculty_display()
    get_faculty_display.short_description = 'Fakülte'
    
    def status_badge(self, obj):
        colors = {
            'approved': '#28a745',
            'pending': '#ffc107',
            'rejected': '#dc3545'
        }
        icons = {
            'approved': '✓',
            'pending': '⏳',
            'rejected': '✗'
        }
        color = colors.get(obj.status, '#6c757d')
        icon = icons.get(obj.status, '')
        return format_html(
            '<span style="background: {}; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem; font-weight: 600;">{} {}</span>',
            color, icon, obj.get_status_display()
        )
    status_badge.short_description = 'Durum'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('user', 'course', 'course__teacher')
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(CourseMaterial)
class CourseMaterialAdmin(admin.ModelAdmin):
    description = "Ders materyallerini (PDF ve video) yönetin. Öğrencilerin ders içeriklerine erişebilmesi için materyal yükleyebilirsiniz."
    
    list_display = ('title', 'course', 'material_type_badge', 'uploaded_by', 'file_size', 'uploaded_at')
    list_filter = ('material_type', 'uploaded_at')
    search_fields = ('title', 'course__name', 'uploaded_by__email', 'uploaded_by__first_name', 'uploaded_by__last_name')
    readonly_fields = ('uploaded_at', 'uploaded_by')
    fieldsets = (
        ('Materyal Bilgileri', {
            'fields': ('course', 'title', 'material_type', 'file', 'description')
        }),
        ('Sistem Bilgileri', {
            'fields': ('uploaded_at', 'uploaded_by'),
            'classes': ('collapse',)
        }),
    )
    list_per_page = 15
    date_hierarchy = 'uploaded_at'
    actions = None
    
    def material_type_badge(self, obj):
        color = '#0d6efd' if obj.material_type == 'video' else '#dc3545'
        icon = '🎥' if obj.material_type == 'video' else '📄'
        return format_html(
            '<span style="background: {}; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">{} {}</span>',
            color, icon, obj.get_material_type_display()
        )
    material_type_badge.short_description = 'Tür'
    
    def file_size(self, obj):
        if obj.file:
            try:
                size = obj.file.size
                for unit in ['B', 'KB', 'MB', 'GB']:
                    if size < 1024.0:
                        return f"{size:.1f} {unit}"
                    size /= 1024.0
                return f"{size:.1f} TB"
            except:
                return "-"
        return "-"
    file_size.short_description = 'Dosya Boyutu'
    
    def save_model(self, request, obj, form, change):
        if not change:  # Yeni oluşturuluyorsa
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    description = "Sistem bildirimlerini görüntüleyin ve yönetin. Kullanıcılara gönderilen tüm bildirimleri buradan takip edebilirsiniz."
    
    list_display = ('user', 'get_user_role', 'message_short', 'is_read_badge', 'created_at')
    list_filter = ('is_read', 'created_at', 'user__role')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'message', 'url')
    list_per_page = 15
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at',)
    raw_id_fields = ('user',)
    actions = None
    
    def get_queryset(self, request):
        """Admin panelinde tüm bildirimleri göster - veri kaybı olmadan"""
        qs = super().get_queryset(request)
        return qs.select_related('user').order_by('-created_at')
    
    def get_user_role(self, obj):
        role_display = obj.user.get_role_display()
        colors = {
            'Akademisyen': '#0ea6c6',
            'Öğrenci': '#28a745',
            'Misafir Öğrenci': '#ffc107'
        }
        color = colors.get(role_display, '#6c757d')
        return format_html(
            '<span style="background: {}; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2; font-weight: 600;">{}</span>',
            color, role_display
        )
    get_user_role.short_description = 'Rol'
    
    def message_short(self, obj):
        if len(obj.message) > 60:
            return obj.message[:60] + '...'
        return obj.message
    message_short.short_description = 'Mesaj'
    
    def is_read_badge(self, obj):
        if obj.is_read:
            return format_html(
                '<span style="background: #28a745; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">✓ Okundu</span>'
            )
        return format_html(
            '<span style="background: #ffc107; color: #212529; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2; font-weight: 500;">'
            '<span style="display: inline-block; width: 6px; height: 6px; background: #212529; border-radius: 50%; margin-right: 0.4rem; vertical-align: middle;"></span>'
            'Okunmadı</span>'
        )
    is_read_badge.short_description = 'Durum'
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    description = "Yoklama kayıtlarını yönetin. Öğrencilerin derslere katılım durumlarını (Geldi/Gelmedi/İzinli) takip edebilirsiniz."
    
    list_display = ('course', 'get_teacher', 'student', 'date', 'status_badge', 'created_at')
    list_filter = ('status', 'date', 'course', 'course__teacher', 'created_at')
    search_fields = ('student__email', 'student__first_name', 'student__last_name', 'course__name', 'course__code', 'course__teacher__email')
    list_per_page = 15
    date_hierarchy = 'date'
    readonly_fields = ('created_at', 'updated_at')
    raw_id_fields = ('course', 'student')
    actions = None
    change_list_template = 'admin/courses/attendance/change_list.html'
    
    def get_teacher(self, obj):
        return obj.course.teacher.get_full_name() or obj.course.teacher.email
    get_teacher.short_description = 'Akademisyen'
    
    def status_badge(self, obj):
        colors = {
            'present': '#28a745',
            'absent': '#dc3545',
        }
        icons = {
            'present': '✓',
            'absent': '✗',
        }
        color = colors.get(obj.status, '#6c757d')
        icon = icons.get(obj.status, '')
        status_text = obj.get_status_display()
        return format_html(
            '<span style="background: {}; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; font-weight: 600; display: inline-block; white-space: nowrap; line-height: 1.2;">{} {}</span>',
            color,
            icon,
            status_text
        )
    status_badge.short_description = 'Durum'
    
    fieldsets = (
        ('Yoklama Bilgileri', {
            'fields': ('course', 'student', 'date', 'status')
        }),
        ('Sistem Bilgileri', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('course', 'course__teacher', 'student').order_by('-date', 'student__first_name', 'student__last_name')
    
    def changelist_view(self, request, extra_context=None):
        """Yoklama görünümünü akademisyen panelindeki gibi göster"""
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        
        # Akademisyen panelindeki gibi ders bazlı yoklama görünümü hazırla
        from django.db.models import Q
        from .models import Enrollment
        from courses.templatetags.date_filters import is_course_time_passed
        
        # Tüm dersleri al (filtrelenmişse filtrelenmiş)
        response = super().changelist_view(request, extra_context=extra_context)
        
        try:
            # Filtrelenmiş queryset'i al
            qs = response.context_data['cl'].queryset
            
            # Ders bazlı gruplama
            courses_data = []
            courses = Course.objects.filter(
                id__in=qs.values_list('course_id', flat=True).distinct()
            ).select_related('teacher').prefetch_related('enrollments', 'attendances')
            
            for course in courses:
                # Derse kayıtlı onaylanmış öğrencileri al
                enrollments = Enrollment.objects.filter(
                    course=course,
                    status=Enrollment.Status.APPROVED
                ).select_related('user').order_by('user__first_name', 'user__last_name')
                
                # Tüm yoklama tarihlerini al
                attendance_dates = qs.filter(course=course).values_list('date', flat=True).distinct().order_by('-date')
                attendance_dates_list = list(attendance_dates)
                
                # Her öğrenci için yoklama durumlarını hazırla
                students_attendance = []
                for enrollment in enrollments:
                    student = enrollment.user
                    attendance_records = {}
                    
                    # Bu öğrencinin tüm yoklama kayıtlarını al
                    for date in attendance_dates_list:
                        try:
                            attendance = qs.get(course=course, student=student, date=date)
                            attendance_records[date] = attendance.status
                        except Attendance.DoesNotExist:
                            attendance_records[date] = None
                    
                    # Tarih sırasına göre status listesi oluştur
                    status_list = [attendance_records.get(date) for date in attendance_dates_list]
                    
                    # İstatistikler
                    student_attendances = qs.filter(course=course, student=student)
                    total_attendance = student_attendances.count()
                    present_count = student_attendances.filter(status=Attendance.Status.PRESENT).count()
                    absent_count = student_attendances.filter(status=Attendance.Status.ABSENT).count()
                    
                    # İzinli mantığı kaldırıldı - sadece geldi/gelmedi
                    attendance_percentage = (present_count / total_attendance * 100) if total_attendance > 0 else 0
                    
                    students_attendance.append({
                        'student': student,
                        'status_list': status_list,
                        'total_attendance': total_attendance,
                        'present_count': present_count,
                        'absent_count': absent_count,
                        'attendance_percentage': round(attendance_percentage, 1)
                    })
                
                # İstatistikler
                total_eligible_students_count = enrollments.count()
                approved_student_count = enrollments.count()
                
                courses_data.append({
                    'course': course,
                    'students_attendance': students_attendance,
                    'attendance_dates': attendance_dates_list,
                    'total_eligible_students_count': total_eligible_students_count,
                    'approved_student_count': approved_student_count,
                    'is_time_passed': is_course_time_passed(course),
                })
            
            extra_context['courses_data'] = courses_data
            extra_context['show_attendance_view'] = True
            
            # Response context'ine ekle
            if hasattr(response, 'context_data'):
                response.context_data.update(extra_context)
            
        except (AttributeError, KeyError) as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Admin attendance view error: {e}")
            pass
        
        return response
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    description = "Sınavları yönetin. Sınav oluşturma, düzenleme, soru ekleme ve sonuçları görüntüleyebilirsiniz."
    
    list_display = ('title', 'course', 'get_teacher', 'total_questions', 'duration', 'passing_score', 'start_date', 'end_date', 'is_active_badge', 'participants_count', 'average_score_display')
    list_filter = ('is_active', 'created_at', 'start_date', 'end_date', 'course__teacher')
    search_fields = ('title', 'description', 'course__name', 'course__code', 'created_by__email', 'created_by__first_name', 'created_by__last_name')
    readonly_fields = ('created_at', 'updated_at', 'created_by')
    fieldsets = (
        ('Temel Bilgiler', {
            'fields': ('course', 'title', 'description', 'created_by')
        }),
        ('Sınav Ayarları', {
            'fields': ('total_questions', 'duration', 'passing_score', 'is_active')
        }),
        ('Tarih ve Saat', {
            'fields': ('start_date', 'end_date')
        }),
        ('Sistem Bilgileri', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    date_hierarchy = 'created_at'
    list_per_page = 15
    raw_id_fields = ('course', 'created_by')
    
    def get_teacher(self, obj):
        return obj.course.teacher.get_full_name() or obj.course.teacher.email
    get_teacher.short_description = 'Akademisyen'
    
    def is_active_badge(self, obj):
        if obj.is_active:
            return format_html(
                '<span style="background: #28a745; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Aktif</span>'
            )
        return format_html(
            '<span style="background: #6c757d; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Pasif</span>'
        )
    is_active_badge.short_description = 'Durum'
    
    def participants_count(self, obj):
        count = obj.get_total_participants()
        if count > 0:
            return format_html('<strong style="color: #0ea6c6;">{}</strong>', count)
        return '-'
    participants_count.short_description = 'Katılımcı'
    
    def average_score_display(self, obj):
        avg = obj.get_average_score()
        if avg > 0:
            color = '#28a745' if avg >= obj.passing_score else '#ffc107'
            return format_html('<span style="color: {}; font-weight: 600;">{}%</span>', color, avg)
        return '-'
    average_score_display.short_description = 'Ortalama Puan'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('course', 'course__teacher', 'created_by').prefetch_related('results')
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    description = "Sınav sorularını yönetin. Soru ekleme, düzenleme ve cevapları yönetebilirsiniz."
    
    list_display = ('exam', 'order', 'question_text_short', 'points', 'answers_count', 'created_at')
    list_filter = ('exam', 'created_at', 'points')
    search_fields = ('question_text', 'exam__title', 'exam__course__name')
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Soru Bilgileri', {
            'fields': ('exam', 'order', 'question_text', 'question_image', 'points')
        }),
        ('Sistem Bilgileri', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    raw_id_fields = ('exam',)
    list_per_page = 15
    
    def question_text_short(self, obj):
        if len(obj.question_text) > 80:
            return obj.question_text[:80] + '...'
        return obj.question_text
    question_text_short.short_description = 'Soru Metni'
    
    def answers_count(self, obj):
        count = obj.answers.count()
        correct_count = obj.answers.filter(is_correct=True).count()
        if count > 0:
            return format_html('<strong style="color: #0ea6c6;">{}</strong> / <span style="color: #28a745;">{} doğru</span>', count, correct_count)
        return format_html('<span style="color: #dc3545;">Cevap yok</span>')
    answers_count.short_description = 'Cevaplar'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('exam', 'exam__course').prefetch_related('answers')
    
    def save_model(self, request, obj, form, change):
        """Soru kaydedilirken zamanı geçen sınavlara soru eklenemez kontrolü (tarih ve saat kontrolü)"""
        from django.utils import timezone
        now = timezone.now()
        
        # Yeni soru ekleniyorsa (change=False)
        if not change:
            # end_date datetime field olduğu için hem tarih hem saat kontrol edilir
            if obj.exam.end_date < now:
                from django.contrib import messages
                messages.error(request, '⏰ Zamanı geçen sınavlara soru eklenemez. Sadece mevcut sorular ve sonuçlar görüntülenebilir.')
                return
        
        super().save_model(request, obj, form, change)
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    description = "Soru cevaplarını yönetin. Çoktan seçmeli soruların cevaplarını ekleyip düzenleyebilirsiniz."
    
    list_display = ('question', 'order', 'answer_text_short', 'is_correct_badge')
    list_filter = ('is_correct', 'question__exam')
    search_fields = ('answer_text', 'question__question_text', 'question__exam__title')
    fieldsets = (
        ('Cevap Bilgileri', {
            'fields': ('question', 'order', 'answer_text', 'is_correct')
        }),
    )
    raw_id_fields = ('question',)
    list_per_page = 15
    
    def answer_text_short(self, obj):
        if len(obj.answer_text) > 60:
            return obj.answer_text[:60] + '...'
        return obj.answer_text
    answer_text_short.short_description = 'Cevap Metni'
    
    def is_correct_badge(self, obj):
        if obj.is_correct:
            return format_html(
                '<span style="background: #28a745; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">✓ Doğru</span>'
            )
        return format_html(
            '<span style="background: #6c757d; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Yanlış</span>'
        )
    is_correct_badge.short_description = 'Durum'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('question', 'question__exam', 'question__exam__course')
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(ExamResult)
class ExamResultAdmin(admin.ModelAdmin):
    description = "Sınav sonuçlarını görüntüleyin. Öğrencilerin sınav performanslarını, puanlarını ve geçme durumlarını takip edebilirsiniz."
    
    list_display = ('student', 'exam', 'score_display', 'correct_answers', 'wrong_answers', 'total_questions', 'is_passed_badge', 'completed_at')
    list_filter = ('is_passed', 'completed_at', 'exam', 'exam__course')
    search_fields = ('student__email', 'student__first_name', 'student__last_name', 'exam__title', 'exam__course__name')
    readonly_fields = ('started_at', 'completed_at')
    fieldsets = (
        ('Sınav Bilgileri', {
            'fields': ('exam', 'student')
        }),
        ('Sonuç Bilgileri', {
            'fields': ('score', 'correct_answers', 'wrong_answers', 'total_questions', 'is_passed')
        }),
        ('Zaman Bilgileri', {
            'fields': ('started_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
    date_hierarchy = 'completed_at'
    list_per_page = 15
    raw_id_fields = ('exam', 'student')
    
    def score_display(self, obj):
        color = '#28a745' if obj.is_passed else '#dc3545'
        return format_html('<span style="color: {}; font-weight: 600; font-size: 1.1rem;">{}%</span>', color, obj.score)
    score_display.short_description = 'Puan'
    
    def is_passed_badge(self, obj):
        if obj.is_passed:
            return format_html(
                '<span style="background: #28a745; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; font-weight: 600; display: inline-block; white-space: nowrap; line-height: 1.2;">✓ Geçti</span>'
            )
        return format_html(
            '<span style="background: #dc3545; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; font-weight: 600; display: inline-block; white-space: nowrap; line-height: 1.2;">✗ Kaldı</span>'
        )
    is_passed_badge.short_description = 'Durum'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('exam', 'exam__course', 'student').order_by('-completed_at', '-started_at')
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    description = "Öğrenci cevaplarını görüntüleyin. Öğrencilerin hangi sorulara hangi cevapları verdiğini ve doğru/yanlış durumlarını takip edebilirsiniz."
    
    list_display = ('exam_result', 'question', 'selected_answer_short', 'is_correct_badge', 'answered_at')
    list_filter = ('is_correct', 'answered_at', 'exam_result__exam')
    search_fields = ('exam_result__student__email', 'exam_result__student__first_name', 'exam_result__student__last_name', 'question__question_text', 'selected_answer__answer_text')
    readonly_fields = ('answered_at',)
    fieldsets = (
        ('Cevap Bilgileri', {
            'fields': ('exam_result', 'question', 'selected_answer', 'is_correct')
        }),
        ('Sistem Bilgileri', {
            'fields': ('answered_at',),
            'classes': ('collapse',)
        }),
    )
    raw_id_fields = ('exam_result', 'question', 'selected_answer')
    list_per_page = 15
    
    def selected_answer_short(self, obj):
        if obj.selected_answer:
            text = obj.selected_answer.answer_text
            if len(text) > 50:
                return text[:50] + '...'
            return text
        return format_html('<span style="color: #6c757d;">Cevap verilmedi</span>')
    selected_answer_short.short_description = 'Seçilen Cevap'
    
    def is_correct_badge(self, obj):
        if obj.is_correct:
            return format_html(
                '<span style="background: #28a745; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">✓ Doğru</span>'
            )
        return format_html(
            '<span style="background: #dc3545; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">✗ Yanlış</span>'
        )
    is_correct_badge.short_description = 'Durum'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('exam_result', 'exam_result__student', 'exam_result__exam', 'question', 'selected_answer')
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)
    
    def add_view(self, request, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().add_view(request, form_url, extra_context)
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['admin_description'] = self.description
        return super().change_view(request, object_id, form_url, extra_context)
