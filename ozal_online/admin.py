from django.contrib import admin
from django.contrib.auth.models import Group
from django.utils.html import format_html
from accounts.forms import AdminEmailAuthenticationForm
from accounts.models import LoginCode, RegisterCode
from django.contrib import admin as django_admin

# Admin site özelleştirmeleri
admin.site.site_header = "Yönetim Paneli"
admin.site.site_title = "Yönetim Paneli"
admin.site.index_title = "Ana Sayfa"

# Admin login formunu email tabanlı yap
admin.site.login_form = AdminEmailAuthenticationForm

# Grupları admin panelinden kaldır
admin.site.unregister(Group)

# LoginCode ve RegisterCode modellerini admin'e ekle
@django_admin.register(LoginCode)
class LoginCodeAdmin(django_admin.ModelAdmin):
    list_display = ('user', 'code', 'created_at', 'expires_at', 'is_used', 'is_valid_display')
    list_filter = ('is_used', 'created_at', 'expires_at')
    search_fields = ('user__email', 'code')
    readonly_fields = ('code', 'created_at', 'expires_at')
    list_per_page = 10
    
    def is_valid_display(self, obj):
        if obj.is_valid():
            return format_html('<span style="background: #28a745; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">Geçerli</span>')
        return format_html('<span style="background: #dc3545; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">Geçersiz</span>')
    is_valid_display.short_description = 'Durum'

@django_admin.register(RegisterCode)
class RegisterCodeAdmin(django_admin.ModelAdmin):
    list_display = ('email', 'code', 'created_at', 'expires_at', 'is_used', 'is_valid_display')
    list_filter = ('is_used', 'created_at', 'expires_at')
    search_fields = ('email', 'code')
    readonly_fields = ('code', 'created_at', 'expires_at')
    list_per_page = 10
    
    def is_valid_display(self, obj):
        if obj.is_valid():
            return format_html('<span style="background: #28a745; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">Geçerli</span>')
        return format_html('<span style="background: #dc3545; color: white; padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">Geçersiz</span>')
    is_valid_display.short_description = 'Durum'

# Admin site'ın get_app_list metodunu override ederek LoginCode ve RegisterCode'u filtrele
original_get_app_list = admin.site.get_app_list

def get_app_list(self, request, app_label=None):
    app_list = original_get_app_list(request, app_label)
    
    # Auth app'ini (Kimlik Doğrulama ve Yetkilendirme) tamamen kaldır
    filtered_app_list = []
    for app in app_list:
        # App label ve name'i kontrol et
        app_label_lower = str(app.get('app_label', '')).lower()
        app_name_lower = str(app.get('name', '')).lower()
        
        # Tüm olası auth app isimlerini kontrol et
        skip_app = False
        if app_label_lower in ['auth', 'authtoken', 'authentication', 'authorization']:
            skip_app = True
        if 'kimlik' in app_name_lower or 'doğrulama' in app_name_lower or 'yetkilendirme' in app_name_lower:
            skip_app = True
        if 'authentication' in app_name_lower or 'authorization' in app_name_lower:
            skip_app = True
        
        if skip_app:
            continue
        
        # Accounts app'i için modelleri filtrele
        if app['app_label'] == 'accounts':
            app['models'] = [
                model for model in app['models']
                if model['object_name'].lower() not in ['logincode', 'registercode']
            ]
        
        filtered_app_list.append(app)
    
    return filtered_app_list

admin.site.get_app_list = get_app_list.__get__(admin.site, admin.site.__class__)
