from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils.html import format_html
from .models import User, StudentProfile, PasswordResetCode, LoginCode, RegisterCode


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    description = "Öğrenci profillerini yönetin. Öğrencilerin fakülte, bölüm ve sınıf bilgilerini görüntüleyip düzenleyebilirsiniz."
    
    list_display = ('user', 'faculty_badge', 'department', 'grade_display')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'department')
    list_filter = ('faculty', 'grade')
    list_per_page = 15
    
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
    description = "Tüm kullanıcıları (öğrenci, akademisyen, misafir) yönetin. Kullanıcı oluşturma, düzenleme, yetkilendirme ve hesap durumlarını kontrol edebilirsiniz."
    
    model = User
    list_display = ('email', 'full_name', 'role_badge', 'is_staff_badge', 'is_active_badge', 'date_joined')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active', 'date_joined')
    ordering = ('-date_joined',)
    list_per_page = 15
    date_hierarchy = 'date_joined'

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Kişisel Bilgiler', {'fields': ('first_name', 'last_name', 'role')}),
        ('İzinler', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Önemli Tarihler', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'role', 'password1', 'password2', 'is_staff', 'is_superuser', 'is_active')
        }),
    )

    search_fields = ('email', 'first_name', 'last_name')
    
    def full_name(self, obj):
        return obj.get_full_name()
    full_name.short_description = 'Ad Soyad'
    
    def role_badge(self, obj):
        colors = {
            'teacher': '#0ea6c6',
            'student': '#28a745',
            'guest': '#ffc107'
        }
        color = colors.get(obj.role, '#6c757d')
        return format_html(
            '<span style="background: {}; color: {}; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; font-weight: 600; display: inline-block; white-space: nowrap; line-height: 1.2;">{}</span>',
            color, 'white' if obj.role != 'guest' else '#212529', obj.get_role_display()
        )
    role_badge.short_description = 'Rol'
    
    def is_staff_badge(self, obj):
        if obj.is_staff:
            return format_html(
                '<span style="background: #28a745; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">✓ Staff</span>'
            )
        return format_html(
            '<span style="background: #6c757d; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">-</span>'
        )
    is_staff_badge.short_description = 'Staff'
    
    def is_active_badge(self, obj):
        if obj.is_active:
            return format_html(
                '<span style="background: #28a745; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Aktif</span>'
            )
        return format_html(
            '<span style="background: #dc3545; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Pasif</span>'
        )
    is_active_badge.short_description = 'Durum'
    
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


@admin.register(PasswordResetCode)
class PasswordResetCodeAdmin(admin.ModelAdmin):
    description = "Şifre sıfırlama kodlarını görüntüleyin. Kullanıcıların şifre sıfırlama işlemlerini takip edebilirsiniz."
    
    list_display = ('user', 'code', 'is_used_badge', 'created_at', 'expires_at', 'is_valid_display')
    list_filter = ('is_used', 'created_at')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'code')
    readonly_fields = ('code', 'created_at', 'expires_at')
    ordering = ('-created_at',)
    list_per_page = 15
    date_hierarchy = 'created_at'
    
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
    
    def is_used_badge(self, obj):
        if obj.is_used:
            return format_html(
                '<span style="background: #6c757d; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Kullanıldı</span>'
            )
        return format_html(
            '<span style="background: #28a745; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Aktif</span>'
        )
    is_used_badge.short_description = 'Durum'
    
    def is_valid_display(self, obj):
        if obj.is_valid():
            return format_html(
                '<span style="color: #28a745; display: inline-block; white-space: nowrap; line-height: 1.2;">✓ Geçerli</span>'
            )
        return format_html(
            '<span style="color: #dc3545; display: inline-block; white-space: nowrap; line-height: 1.2;">✗ Geçersiz</span>'
        )
    is_valid_display.short_description = 'Geçerlilik'


@admin.register(LoginCode)
class LoginCodeAdmin(admin.ModelAdmin):
    description = "Giriş doğrulama kodlarını görüntüleyin. Kullanıcıların giriş işlemlerinde kullanılan doğrulama kodlarını takip edebilirsiniz."
    
    list_display = ('user', 'code', 'is_used_badge', 'created_at', 'expires_at', 'is_valid_display')
    list_filter = ('is_used', 'created_at')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'code')
    readonly_fields = ('code', 'created_at', 'expires_at')
    ordering = ('-created_at',)
    list_per_page = 15
    date_hierarchy = 'created_at'
    actions = None
    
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
    
    def is_used_badge(self, obj):
        if obj.is_used:
            return format_html(
                '<span style="background: #6c757d; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Kullanıldı</span>'
            )
        return format_html(
            '<span style="background: #28a745; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Aktif</span>'
        )
    is_used_badge.short_description = 'Durum'
    
    def is_valid_display(self, obj):
        if obj.is_valid():
            return format_html(
                '<span style="color: #28a745; display: inline-block; white-space: nowrap; line-height: 1.2;">✓ Geçerli</span>'
            )
        return format_html(
            '<span style="color: #dc3545; display: inline-block; white-space: nowrap; line-height: 1.2;">✗ Geçersiz</span>'
        )
    is_valid_display.short_description = 'Geçerlilik'


@admin.register(RegisterCode)
class RegisterCodeAdmin(admin.ModelAdmin):
    description = "Kayıt doğrulama kodlarını görüntüleyin. Yeni kullanıcı kayıt işlemlerinde kullanılan doğrulama kodlarını takip edebilirsiniz."
    
    list_display = ('email', 'code', 'is_used_badge', 'created_at', 'expires_at', 'is_valid_display')
    list_filter = ('is_used', 'created_at')
    search_fields = ('email', 'code')
    readonly_fields = ('code', 'created_at', 'expires_at')
    ordering = ('-created_at',)
    list_per_page = 15
    date_hierarchy = 'created_at'
    actions = None
    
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
    
    def is_used_badge(self, obj):
        if obj.is_used:
            return format_html(
                '<span style="background: #6c757d; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Kullanıldı</span>'
            )
        return format_html(
            '<span style="background: #28a745; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; display: inline-block; white-space: nowrap; line-height: 1.2;">Aktif</span>'
        )
    is_used_badge.short_description = 'Durum'
    
    def is_valid_display(self, obj):
        if obj.is_valid():
            return format_html(
                '<span style="color: #28a745; display: inline-block; white-space: nowrap; line-height: 1.2;">✓ Geçerli</span>'
            )
        return format_html(
            '<span style="color: #dc3545; display: inline-block; white-space: nowrap; line-height: 1.2;">✗ Geçersiz</span>'
        )
    is_valid_display.short_description = 'Geçerlilik'
