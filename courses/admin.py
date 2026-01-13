from django.contrib import admin
from django.utils.html import format_html
from .models import Course, Enrollment, Notification, Attendance, CourseMaterial


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'teacher', 'get_faculty_display', 'allowed_department', 'get_grade_display', 'schedule', 'is_live_badge', 'enrollment_count')
    search_fields = ('name', 'code', 'teacher__email', 'teacher__first_name', 'teacher__last_name', 'allowed_department')
    list_filter = ('is_live', 'teacher', 'allowed_faculty', 'allowed_grade')
    fields = ('name', 'teacher', 'schedule', 'course_date', 'is_live', 'allowed_faculty', 'allowed_department', 'allowed_grade')
    readonly_fields = ('code',)
    autocomplete_fields = ['teacher']
    list_per_page = 10
    
    def get_faculty_display(self, obj):
        return obj.get_allowed_faculty_display()
    get_faculty_display.short_description = 'Fakülte'
    
    def get_grade_display(self, obj):
        return f"{obj.allowed_grade}. Sınıf"
    get_grade_display.short_description = 'Sınıf'
    
    def is_live_badge(self, obj):
        if obj.is_live:
            return format_html('<span style="background: #28a745; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">Canlı</span>')
        return format_html('<span style="background: #6c757d; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">Pasif</span>')
    is_live_badge.short_description = 'Durum'
    
    def enrollment_count(self, obj):
        count = obj.enrollments.filter(status='approved').count()
        return format_html('<strong style="color: var(--mtu-blue);">{}</strong>', count)
    enrollment_count.short_description = 'Kayıtlı Öğrenci'
    
    def get_queryset(self, request):
        """Admin panelinde tüm dersleri göster"""
        qs = super().get_queryset(request)
        return qs.select_related('teacher').prefetch_related('enrollments')
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Teacher alanı için sadece teacher rolündeki kullanıcıları göster"""
        if db_field.name == "teacher":
            from accounts.models import User
            kwargs["queryset"] = User.objects.filter(role='teacher').order_by('first_name', 'last_name', 'email')
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('user', 'course', 'status_badge', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'course__name', 'course__code')
    list_per_page = 10
    date_hierarchy = 'created_at'
    
    def status_badge(self, obj):
        colors = {
            'approved': '#28a745',
            'pending': '#ffc107',
            'rejected': '#dc3545'
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html('<span style="background: {}; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem; font-weight: 600;">{}</span>', color, obj.get_status_display())
    status_badge.short_description = 'Durum'


@admin.register(CourseMaterial)
class CourseMaterialAdmin(admin.ModelAdmin):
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
    list_per_page = 10
    date_hierarchy = 'uploaded_at'
    
    def material_type_badge(self, obj):
        color = '#0d6efd' if obj.material_type == 'video' else '#dc3545'
        icon = '🎥' if obj.material_type == 'video' else '📄'
        return format_html('<span style="background: {}; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">{} {}</span>', color, icon, obj.get_material_type_display())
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


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'message_short', 'is_read_badge', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'message')
    list_per_page = 10
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at',)
    
    def message_short(self, obj):
        if len(obj.message) > 50:
            return obj.message[:50] + '...'
        return obj.message
    message_short.short_description = 'Mesaj'
    
    def is_read_badge(self, obj):
        if obj.is_read:
            return format_html(
                '<span style="background: #28a745; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem; display: inline-block; white-space: nowrap;">✓ Okundu</span>'
            )
        return format_html(
            '<span style="background: #ffc107; color: #212529; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem; display: inline-block; white-space: nowrap; position: relative; font-weight: 500;">'
            '<span style="display: inline-block; width: 6px; height: 6px; background: #212529; border-radius: 50%; margin-right: 0.4rem; vertical-align: middle;"></span>'
            'Okunmadı</span>'
        )
    is_read_badge.short_description = 'Durum'
