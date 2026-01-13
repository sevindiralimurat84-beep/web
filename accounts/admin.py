from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils.html import format_html
import secrets
from .models import User, StudentProfile, PasswordResetCode
from .forms import AdminUserCreationForm


class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    can_delete = False
    verbose_name_plural = 'Öğrenci Profil Bilgileri'
    fields = ('faculty', 'department', 'grade', 'university', 'is_completed')
    extra = 0
    max_num = 1

@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'faculty_badge', 'department', 'grade_display')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'department')
    list_filter = ('faculty', 'grade')
    list_per_page = 10
    
    def faculty_badge(self, obj):
        if obj.faculty:
            return obj.get_faculty_display()
        return '-'
    faculty_badge.short_description = 'Fakülte'
    
    def grade_display(self, obj):
        if obj.grade:
            return f"{obj.grade}. Sınıf"
        return '-'
    grade_display.short_description = 'Sınıf'


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    model = User
    list_display = ('email', 'full_name', 'role_badge', 'is_staff_badge', 'is_active_badge', 'date_joined')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active', 'date_joined')
    ordering = ('-date_joined',)
    list_per_page = 10
    date_hierarchy = 'date_joined'
    inlines = [StudentProfileInline]
    add_form = AdminUserCreationForm

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Kişisel Bilgiler', {'fields': ('first_name', 'last_name', 'role')}),
        ('İzinler', {'fields': ('is_active', 'is_staff', 'is_superuser')}),
        ('Önemli Tarihler', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'role', 'is_staff', 'is_superuser', 'is_active')
        }),
    )

    search_fields = ('email', 'first_name', 'last_name')
    
    def save_model(self, request, obj, form, change):
        """Kullanıcı kaydedilirken otomatik şifre oluştur"""
        if not change:  # Yeni kullanıcı ekleniyorsa
            # Rastgele şifre oluştur
            password = secrets.token_urlsafe(12)
            obj.set_password(password)
        super().save_model(request, obj, form, change)
        
        # StudentProfile yoksa oluştur (sadece yeni kullanıcı için)
        if not change and not hasattr(obj, 'profile'):
            StudentProfile.objects.create(user=obj)
    
    def full_name(self, obj):
        return obj.get_full_name()
    full_name.short_description = 'Ad Soyad'
    
    def role_badge(self, obj):
        if obj.role == 'guest':
            # Misafir Öğrenci için özel tasarım
            return format_html(
                '<span style="background: #555555; color: white; padding: 0.5rem 0.75rem; border-radius: 12px; font-size: 0.85rem; display: inline-flex; align-items: center; gap: 0.5rem; font-weight: 500; white-space: nowrap;">'
                '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" style="flex-shrink: 0;">'
                '<path d="M12 12C14.21 12 16 10.21 16 8C16 5.79 14.21 4 12 4C9.79 4 8 5.79 8 8C8 10.21 9.79 12 12 12ZM12 14C9.33 14 4 15.34 4 18V20H20V18C20 15.34 14.67 14 12 14Z" fill="#9C27B0"/>'
                '</svg>'
                '<span style="display: flex; flex-direction: column; line-height: 1.2;">'
                '<span>Misafir</span>'
                '<span>Öğrenci</span>'
                '</span>'
                '</span>'
            )
        
        colors = {
            'teacher': '#667eea',
            'student': '#f5576c',
        }
        color = colors.get(obj.role, '#6c757d')
        icons = {
            'teacher': '👨‍🏫',
            'student': '👨‍🎓',
        }
        icon = icons.get(obj.role, '👤')
        return format_html('<span style="background: {}; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem; font-weight: 600; display: inline-block; white-space: nowrap;">{} {}</span>', color, icon, obj.get_role_display())
    role_badge.short_description = 'Rol'
    
    def is_staff_badge(self, obj):
        if obj.is_staff:
            return format_html('<span style="background: #28a745; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">✓ Staff</span>')
        return format_html('<span style="background: #6c757d; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">-</span>')
    is_staff_badge.short_description = 'Staff'
    
    def is_active_badge(self, obj):
        if obj.is_active:
            return format_html('<span style="background: #28a745; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">Aktif</span>')
        return format_html('<span style="background: #dc3545; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">Pasif</span>')
    is_active_badge.short_description = 'Durum'


@admin.register(PasswordResetCode)
class PasswordResetCodeAdmin(admin.ModelAdmin):
    list_display = ('user', 'code', 'is_used_badge', 'created_at', 'expires_at', 'is_valid_display')
    list_filter = ('is_used', 'created_at')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'code')
    readonly_fields = ('code', 'created_at', 'expires_at')
    ordering = ('-created_at',)
    list_per_page = 10
    date_hierarchy = 'created_at'
    
    def is_used_badge(self, obj):
        if obj.is_used:
            return format_html('<span style="background: #6c757d; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">Kullanıldı</span>')
        return format_html('<span style="background: #28a745; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">Aktif</span>')
    is_used_badge.short_description = 'Durum'
    
    def is_valid_display(self, obj):
        if obj.is_valid():
            return format_html('<span style="color: #28a745;">✓ Geçerli</span>')
        return format_html('<span style="color: #dc3545;">✗ Geçersiz</span>')
    is_valid_display.short_description = 'Geçerlilik'
