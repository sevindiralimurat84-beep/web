from django.contrib import admin
from django.urls import path
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils.html import format_html
from .models import SiteSettings, LogEntry
from accounts.models import User

# Admin site özelleştirmeleri
admin.site.site_header = "Malatya Turgut Özal Üniversitesi"
admin.site.site_title = "Yönetim Paneli"
admin.site.index_title = "Site Yönetimi"

# Admin: sadece giriş ekranı — index ve tüm yönetim sayfaları kapatıldı
def custom_admin_index(request, extra_context=None):
    from django.shortcuts import redirect
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('/')
    return redirect('/admin/login/')

admin.site.index = custom_admin_index


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    """Site ayarları admin"""
    
    def has_add_permission(self, request):
        # Sadece bir tane ayar objesi olabilir
        return not SiteSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        # Ayarları silmeye izin verme
        return False
    
    def changelist_view(self, request, extra_context=None):
        """Changelist yerine direkt settings sayfasına yönlendir"""
        from django.shortcuts import redirect
        site_settings = SiteSettings.load()
        return redirect('admin:ozal_online_sitesettings_change', site_settings.pk)
    
    def get_fieldsets(self, request, obj=None):
        """Section parametresine göre fieldsets döndür"""
        section = request.GET.get('section', '')
        
        # Section'a göre fieldsets filtrele
        if section == 'site_info':
            return (
                ('Site Bilgileri', {
                    'fields': ('site_name', 'site_description', 'university_name', 'platform_name')
                }),
            )
        elif section == 'contact':
            return (
                ('İletişim Bilgileri', {
                    'fields': ('contact_email', 'contact_phone', 'contact_address')
                }),
            )
        elif section == 'appearance':
            return (
                ('Görünüm ve Tasarım Ayarları', {
                    'fields': ('primary_color', 'secondary_color', 'accent_color', 'background_color', 'text_color', 'link_color', 'button_color')
                }),
                ('Logo ve İkon Ayarları', {
                    'fields': ('logo', 'logo_width', 'logo_height', 'favicon', 'apple_touch_icon', 'og_image')
                }),
                ('Tipografi Ayarları', {
                    'fields': ('font_family', 'heading_font', 'body_font_size', 'heading_font_size_h1', 'heading_font_size_h2', 'heading_font_size_h3')
                }),
                ('Layout ve Tema Ayarları', {
                    'fields': ('theme_mode', 'layout_width', 'sidebar_position', 'header_style', 'footer_style')
                }),
                ('Header ve Footer Ayarları', {
                    'fields': ('header_text', 'footer_text', 'footer_copyright', 'show_footer_links', 'footer_links')
                }),
            )
        elif section == 'email':
            return (
                ('E-posta Ayarları', {
                    'fields': ('email_enabled', 'email_host', 'email_port', 'email_use_tls', 
                              'email_host_user', 'email_host_password', 'email_from')
                }),
                ('Bildirim Şablonları', {
                    'fields': ('email_welcome_enabled', 'email_course_reminder', 'email_reminder_hours_before')
                }),
            )
        elif section == 'security':
            return (
                ('Güvenlik Ayarları', {
                    'fields': ('login_attempt_limit', 'session_timeout_minutes', 'two_factor_enabled')
                }),
            )
        elif section == 'security_headers':
            return (
                ('Güvenlik Headers', {
                    'fields': ('enable_security_headers', 'content_security_policy', 'x_frame_options')
                }),
            )
        elif section == 'ssl':
            return (
                ('SSL/TLS Ayarları', {
                    'fields': ('force_https', 'hsts_enabled', 'hsts_max_age')
                }),
            )
        elif section == 'seo':
            return (
                ('Site URL ve SEO Ayarları', {
                    'fields': ('site_url', 'canonical_url', 'robots_txt', 'sitemap_enabled')
                }),
            )
        elif section == 'cookie':
            return (
                ('Cookie ve GDPR Ayarları', {
                    'fields': ('cookie_consent_enabled', 'cookie_consent_message', 'cookie_consent_button_text', 'privacy_policy_url', 'terms_of_service_url', 'gdpr_enabled')
                }),
            )
        elif section == 'recaptcha':
            return (
                ('ReCAPTCHA Ayarları', {
                    'fields': ('recaptcha_enabled', 'recaptcha_site_key', 'recaptcha_secret_key')
                }),
            )
        elif section == 'custom_code':
            return (
                ('Özel CSS ve JavaScript', {
                    'fields': ('custom_css', 'custom_js_header', 'custom_js_footer', 'custom_html_header', 'custom_html_footer')
                }),
            )
        elif section == 'registration':
            return (
                ('Kayıt ve Giriş Ayarları', {
                    'fields': ('registration_enabled', 'registration_requires_verification', 'registration_auto_approve', 'login_with_email', 'login_with_username')
                }),
            )
        elif section == 'features':
            return (
                ('Özellik Bayrakları', {
                    'fields': ('feature_comments', 'feature_ratings', 'feature_search', 'feature_notifications', 'feature_messaging', 'feature_forum', 'feature_certificates', 'feature_badges', 'feature_gamification')
                }),
            )
        elif section == 'search':
            return (
                ('Arama ve Filtreleme', {
                    'fields': ('search_enabled', 'search_min_length', 'search_results_per_page', 'enable_advanced_search')
                }),
            )
        elif section == 'comments':
            return (
                ('Yorum ve Etkileşim', {
                    'fields': ('comments_enabled', 'comments_require_approval', 'comments_per_page', 'allow_anonymous_comments')
                }),
            )
        elif section == 'performance':
            return (
                ('Performans Ayarları', {
                    'fields': ('cache_enabled', 'cache_timeout_seconds', 'pagination_items_per_page', 'max_upload_size_mb')
                }),
            )
        elif section == 'cdn':
            return (
                ('CDN ve Statik Dosya Ayarları', {
                    'fields': ('cdn_enabled', 'cdn_url', 'static_files_cdn', 'media_files_cdn')
                }),
            )
        elif section == 'social':
            return (
                ('Sosyal Medya ve SEO', {
                    'fields': ('facebook_url', 'twitter_url', 'instagram_url', 'linkedin_url', 'youtube_url',
                              'meta_keywords', 'meta_description', 'google_analytics_id')
                }),
            )
        elif section == 'payment':
            return (
                ('Ödeme ve Abonelik', {
                    'fields': ('payment_enabled', 'payment_gateway', 'subscription_enabled')
                }),
            )
        elif section == 'course':
            return (
                ('Ders Ayarları', {
                    'fields': ('course_auto_approve', 'course_max_students', 'course_min_students',
                              'allow_guest_enrollment', 'course_rating_enabled')
                }),
                ('Google Meet Ayarları', {
                    'fields': ('google_meet_enabled', 'google_meet_auto_create', 'google_credentials_file', 'google_token_file', 'google_oauth_redirect_uri')
                }),
            )
        elif section == 'notification':
            return (
                ('Bildirim Şablonları', {
                    'fields': ('email_welcome_enabled', 'email_course_reminder', 'email_reminder_hours_before')
                }),
                ('Bildirim Ayarları', {
                    'fields': ('notification_enabled', 'email_notifications')
                }),
            )
        elif section == 'api':
            return (
                ('Genel API Ayarları', {
                    'fields': ('api_enabled', 'api_rate_limit', 'api_key')
                }),
                ('Google Calendar API Ayarları', {
                    'fields': ('google_meet_enabled', 'google_meet_auto_create', 'google_credentials_file', 'google_token_file', 'google_oauth_redirect_uri'),
                    'description': 'Google Meet toplantıları oluşturmak için Google Calendar API yapılandırması'
                }),
            )
        elif section == 'newsletter':
            return (
                ('Newsletter Ayarları', {
                    'fields': ('newsletter_enabled', 'newsletter_provider', 'newsletter_api_key')
                }),
            )
        elif section == 'pages':
            return (
                ('Hakkında ve İletişim Sayfaları', {
                    'fields': ('about_page_content', 'contact_page_enabled', 'contact_form_enabled', 'contact_form_email')
                }),
                ('Özel Sayfalar', {
                    'fields': ('custom_page_1_title', 'custom_page_1_content', 'custom_page_1_url', 'custom_page_2_title', 'custom_page_2_content', 'custom_page_2_url')
                }),
            )
        elif section == 'widgets':
            return (
                ('Widget ve Bileşen Ayarları', {
                    'fields': ('show_breadcrumbs', 'show_sidebar', 'show_related_posts', 'show_share_buttons', 'show_print_button', 'show_back_to_top')
                }),
            )
        elif section == 'animations':
            return (
                ('Animasyon ve Efektler', {
                    'fields': ('enable_animations', 'animation_speed', 'enable_parallax', 'enable_lazy_loading')
                }),
            )
        elif section == 'mobile':
            return (
                ('Mobil Uyumluluk', {
                    'fields': ('mobile_menu_style', 'mobile_friendly', 'responsive_breakpoints')
                }),
            )
        elif section == 'logging':
            return (
                ('Logging ve Hata Raporlama', {
                    'fields': ('logging_enabled', 'log_level', 'error_reporting_enabled', 'error_reporting_email', 'sentry_dsn')
                }),
                ('Log Ayarları', {
                    'fields': ('log_retention_count', 'log_auto_cleanup'),
                    'description': 'Log kayıtlarının saklanma ayarları. Otomatik temizleme aktif olduğunda, belirlenen limit aşıldığında en eski loglar silinir.'
                }),
            )
        elif section == 'monitoring':
            return (
                ('Performans İzleme', {
                    'fields': ('performance_monitoring', 'enable_page_speed', 'enable_analytics')
                }),
            )
        elif section == 'ip_control':
            return (
                ('IP ve Erişim Kontrolü', {
                    'fields': ('ip_whitelist', 'ip_blacklist', 'rate_limit_enabled', 'rate_limit_per_minute')
                }),
            )
        elif section == 'backup':
            return (
                ('Yedekleme Ayarları', {
                    'fields': ('backup_enabled', 'backup_frequency', 'backup_retention_days')
                }),
            )
        elif section == 'locale':
            return (
                ('Dil ve Bölge', {
                    'fields': ('default_language', 'timezone', 'date_format', 'time_format')
                }),
            )
        elif section == 'general':
            return (
                ('Genel Ayarlar', {
                    'fields': ('maintenance_mode', 'maintenance_message', 'max_file_size_mb', 'allowed_file_types')
                }),
            )
        
        # Varsayılan olarak tüm fieldsets
        return self.fieldsets
    
    fieldsets = (
        ('Site Bilgileri', {
            'fields': ('site_name', 'site_description', 'university_name', 'platform_name')
        }),
        ('İletişim Bilgileri', {
            'fields': ('contact_email', 'contact_phone', 'contact_address')
        }),
        ('Görünüm ve Tasarım Ayarları', {
            'fields': ('primary_color', 'secondary_color', 'accent_color', 'background_color', 'text_color', 'link_color', 'button_color')
        }),
        ('Logo ve İkon Ayarları', {
            'fields': ('logo', 'logo_width', 'logo_height', 'favicon', 'apple_touch_icon', 'og_image'),
            'classes': ('collapse',)
        }),
        ('Tipografi Ayarları', {
            'fields': ('font_family', 'heading_font', 'body_font_size', 'heading_font_size_h1', 'heading_font_size_h2', 'heading_font_size_h3'),
            'classes': ('collapse',)
        }),
        ('Layout ve Tema Ayarları', {
            'fields': ('theme_mode', 'layout_width', 'sidebar_position', 'header_style', 'footer_style'),
            'classes': ('collapse',)
        }),
        ('Header ve Footer Ayarları', {
            'fields': ('header_text', 'footer_text', 'footer_copyright', 'show_footer_links', 'footer_links'),
            'classes': ('collapse',)
        }),
        ('Site URL ve SEO Ayarları', {
            'fields': ('site_url', 'canonical_url', 'robots_txt', 'sitemap_enabled'),
            'classes': ('collapse',)
        }),
        ('Cookie ve GDPR Ayarları', {
            'fields': ('cookie_consent_enabled', 'cookie_consent_message', 'cookie_consent_button_text', 'privacy_policy_url', 'terms_of_service_url', 'gdpr_enabled'),
            'classes': ('collapse',)
        }),
        ('ReCAPTCHA Ayarları', {
            'fields': ('recaptcha_enabled', 'recaptcha_site_key', 'recaptcha_secret_key'),
            'classes': ('collapse',)
        }),
        ('Özel CSS ve JavaScript', {
            'fields': ('custom_css', 'custom_js_header', 'custom_js_footer', 'custom_html_header', 'custom_html_footer'),
            'classes': ('collapse',)
        }),
        ('Kayıt ve Giriş Ayarları', {
            'fields': ('registration_enabled', 'registration_requires_verification', 'registration_auto_approve', 'login_with_email', 'login_with_username'),
            'classes': ('collapse',)
        }),
        ('Özellik Bayrakları', {
            'fields': ('feature_comments', 'feature_ratings', 'feature_search', 'feature_notifications', 'feature_messaging', 'feature_forum', 'feature_certificates', 'feature_badges', 'feature_gamification'),
            'classes': ('collapse',)
        }),
        ('Arama ve Filtreleme', {
            'fields': ('search_enabled', 'search_min_length', 'search_results_per_page', 'enable_advanced_search'),
            'classes': ('collapse',)
        }),
        ('Yorum ve Etkileşim', {
            'fields': ('comments_enabled', 'comments_require_approval', 'comments_per_page', 'allow_anonymous_comments'),
            'classes': ('collapse',)
        }),
        ('E-posta Ayarları', {
            'fields': ('email_enabled', 'email_host', 'email_port', 'email_use_tls', 
                      'email_host_user', 'email_host_password', 'email_from'),
            'classes': ('collapse',)
        }),
        ('Güvenlik Ayarları', {
            'fields': ('login_attempt_limit', 'session_timeout_minutes', 'two_factor_enabled'),
            'classes': ('collapse',)
        }),
        ('Güvenlik Headers', {
            'fields': ('enable_security_headers', 'content_security_policy', 'x_frame_options'),
            'classes': ('collapse',)
        }),
        ('SSL/TLS Ayarları', {
            'fields': ('force_https', 'hsts_enabled', 'hsts_max_age'),
            'classes': ('collapse',)
        }),
        ('IP ve Erişim Kontrolü', {
            'fields': ('ip_whitelist', 'ip_blacklist', 'rate_limit_enabled', 'rate_limit_per_minute'),
            'classes': ('collapse',)
        }),
        ('Performans Ayarları', {
            'fields': ('cache_enabled', 'cache_timeout_seconds', 'pagination_items_per_page', 'max_upload_size_mb'),
            'classes': ('collapse',)
        }),
        ('CDN ve Statik Dosya Ayarları', {
            'fields': ('cdn_enabled', 'cdn_url', 'static_files_cdn', 'media_files_cdn'),
            'classes': ('collapse',)
        }),
        ('Sosyal Medya ve SEO', {
            'fields': ('facebook_url', 'twitter_url', 'instagram_url', 'linkedin_url', 'youtube_url',
                      'meta_keywords', 'meta_description', 'google_analytics_id'),
            'classes': ('collapse',)
        }),
        ('Ödeme ve Abonelik', {
            'fields': ('payment_enabled', 'payment_gateway', 'subscription_enabled'),
            'classes': ('collapse',)
        }),
        ('Ders Ayarları', {
            'fields': ('course_auto_approve', 'course_max_students', 'course_min_students',
                      'allow_guest_enrollment', 'course_rating_enabled'),
            'classes': ('collapse',)
        }),
        ('Google Meet Ayarları', {
            'fields': ('google_meet_enabled', 'google_meet_auto_create', 'google_credentials_file', 'google_token_file', 'google_oauth_redirect_uri'),
            'classes': ('collapse',)
        }),
        ('Bildirim Ayarları', {
            'fields': ('notification_enabled', 'email_notifications')
        }),
        ('Bildirim Şablonları', {
            'fields': ('email_welcome_enabled', 'email_course_reminder', 'email_reminder_hours_before'),
            'classes': ('collapse',)
        }),
        ('API Ayarları', {
            'fields': ('api_enabled', 'api_rate_limit', 'api_key'),
            'classes': ('collapse',)
        }),
        ('Newsletter Ayarları', {
            'fields': ('newsletter_enabled', 'newsletter_provider', 'newsletter_api_key'),
            'classes': ('collapse',)
        }),
        ('Hakkında ve İletişim Sayfaları', {
            'fields': ('about_page_content', 'contact_page_enabled', 'contact_form_enabled', 'contact_form_email'),
            'classes': ('collapse',)
        }),
        ('Özel Sayfalar', {
            'fields': ('custom_page_1_title', 'custom_page_1_content', 'custom_page_1_url', 'custom_page_2_title', 'custom_page_2_content', 'custom_page_2_url'),
            'classes': ('collapse',)
        }),
        ('Widget ve Bileşen Ayarları', {
            'fields': ('show_breadcrumbs', 'show_sidebar', 'show_related_posts', 'show_share_buttons', 'show_print_button', 'show_back_to_top'),
            'classes': ('collapse',)
        }),
        ('Animasyon ve Efektler', {
            'fields': ('enable_animations', 'animation_speed', 'enable_parallax', 'enable_lazy_loading'),
            'classes': ('collapse',)
        }),
        ('Mobil Uyumluluk', {
            'fields': ('mobile_menu_style', 'mobile_friendly', 'responsive_breakpoints'),
            'classes': ('collapse',)
        }),
        ('Logging ve Hata Raporlama', {
            'fields': ('logging_enabled', 'log_level', 'error_reporting_enabled', 'error_reporting_email', 'sentry_dsn'),
            'classes': ('collapse',)
        }),
        ('Log Ayarları', {
            'fields': ('log_retention_count', 'log_auto_cleanup'),
            'classes': ('collapse',),
            'description': 'Log kayıtlarının saklanma ayarları. Otomatik temizleme aktif olduğunda, belirlenen limit aşıldığında en eski loglar silinir.'
        }),
        ('Performans İzleme', {
            'fields': ('performance_monitoring', 'enable_page_speed', 'enable_analytics'),
            'classes': ('collapse',)
        }),
        ('Yedekleme Ayarları', {
            'fields': ('backup_enabled', 'backup_frequency', 'backup_retention_days'),
            'classes': ('collapse',)
        }),
        ('Dil ve Bölge', {
            'fields': ('default_language', 'timezone', 'date_format', 'time_format'),
            'classes': ('collapse',)
        }),
        ('Genel Ayarlar', {
            'fields': ('maintenance_mode', 'maintenance_message', 'max_file_size_mb', 'allowed_file_types')
        }),
    )
    
    list_display = ('__str__', 'site_name', 'university_name', 'maintenance_mode')
    list_display_links = ('__str__',)
    list_per_page = 15


# Log mesaj kodları -> Türkçe açıklama (liste ve detayda kullanılır)
LOG_MESSAGE_LABELS = {
    'LOGIN_SUCCESS': 'Giriş başarılı',
    'LOGOUT': 'Çıkış yapıldı',
    'LOGIN_FAILED': 'Başarısız giriş denemesi',
    'LOG_TEST': 'Test logu',
    'ADMIN_CHANGE': 'Yönetim paneli değişikliği',
}

# Seviye kodu -> Türkçe etiket (badge için)
LOG_LEVEL_LABELS = {
    'DEBUG': 'Hata Ayıklama',
    'INFO': 'Bilgi',
    'WARNING': 'Uyarı',
    'ERROR': 'Hata',
    'CRITICAL': 'Kritik',
}


@admin.register(LogEntry)
class LogEntryAdmin(admin.ModelAdmin):
    """Log kayıtları admin – detaylı ve Türkçe listeleme"""
    description = "Sistem log kayıtları: giriş/çıkış, başarısız girişler, yönetim paneli işlemleri. Seviye, olay türü, kullanıcı, IP ve tarihe göre filtreleyebilirsiniz."

    list_display = (
        'id',
        'level_badge',
        'message_display',
        'detail_display',
        'module_display',
        'user_display',
        'ip_display',
        'request_method_display',
        'created_at_formatted',
    )
    list_filter = ('level', 'module', 'created_at', 'request_method')
    search_fields = (
        'message', 'detail', 'module',
        'user__email', 'user__first_name', 'user__last_name',
        'ip_address', 'request_path', 'exception_type', 'user_agent',
    )
    readonly_fields = (
        'level', 'message', 'detail', 'module', 'user',
        'ip_address', 'request_path', 'request_method', 'user_agent',
        'exception_type', 'traceback', 'extra_data_formatted', 'created_at',
    )
    ordering = ('-created_at',)
    list_per_page = 25
    date_hierarchy = 'created_at'
    list_display_links = ('message_display', 'id')

    fieldsets = (
        ('Olay Özeti', {
            'fields': ('level', 'message', 'detail', 'module', 'created_at'),
            'description': 'Log seviyesi (Bilgi/Uyarı/Hata), olay kodu ve okunabilir kısa özet. Modül: kaydın geldiği uygulama bölümü.',
        }),
        ('Kullanıcı ve İstek Bilgisi', {
            'fields': ('user', 'ip_address', 'request_path', 'request_method', 'user_agent'),
            'classes': ('collapse',),
            'description': 'İşlemi yapan kullanıcı, IP adresi, istek yolu (URL), HTTP metodu (GET/POST) ve tarayıcı bilgisi.',
        }),
        ('Hata Detayları', {
            'fields': ('exception_type', 'traceback'),
            'classes': ('collapse',),
            'description': 'Hata oluştuysa: hata türü ve teknik izleme (traceback) metni.',
        }),
        ('Ek Veri (JSON)', {
            'fields': ('extra_data_formatted',),
            'classes': ('collapse',),
            'description': 'Ek bilgiler (ör. denenen e-posta, POST anahtarları). Otomatik biçimlendirilmiş gösterim.',
        }),
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    def level_badge(self, obj):
        colors = {
            'DEBUG': '#6c757d',
            'INFO': '#0ea6c6',
            'WARNING': '#f59e0b',
            'ERROR': '#dc3545',
            'CRITICAL': '#991b1b',
        }
        color = colors.get(obj.level, '#6c757d')
        label = LOG_LEVEL_LABELS.get(obj.level, obj.level)
        return format_html(
            '<span style="background: {}; color: white; padding: 0.25rem 0.6rem; border-radius: 12px; font-size: 0.8rem; font-weight: 600;">{}</span>',
            color, label
        )
    level_badge.short_description = 'Seviye'

    def message_display(self, obj):
        """Türkçe anlaşılır olay etiketi"""
        raw = (obj.message or '').strip()
        label = LOG_MESSAGE_LABELS.get(raw, raw)
        if not label:
            label = raw.replace('_', ' ').title() if raw else '—'
        if len(label) > 55:
            return label[:55] + '…'
        return label
    message_display.short_description = 'Olay'

    def detail_display(self, obj):
        """Detay / özet: denenen hesap, istek yolu vb."""
        if obj.detail:
            text = obj.detail
        else:
            extra = obj.extra_data or {}
            attempted = extra.get('attempted')
            if attempted:
                text = f"Denenen hesap: {attempted}"
            elif obj.request_path:
                text = obj.request_path[:80] + ('…' if len(obj.request_path) > 80 else '')
            else:
                text = '—'
        if len(text) > 65:
            return text[:65] + '…'
        return text or '—'
    detail_display.short_description = 'Detay'

    def module_display(self, obj):
        """Modül etiketi (boşsa tire)"""
        return (obj.module or '').strip() or '—'
    module_display.short_description = 'Modül'

    def user_display(self, obj):
        if obj.user:
            name = obj.user.get_full_name() or obj.user.email
            return format_html(
                '<a href="/admin/accounts/user/{}/change/">{}<br><small>{}</small></a>',
                obj.user.id, name, obj.user.email
            )
        return '—'
    user_display.short_description = 'Kullanıcı'

    def ip_display(self, obj):
        return obj.ip_address or '—'
    ip_display.short_description = 'IP'

    def request_method_display(self, obj):
        return obj.request_method or '—'
    request_method_display.short_description = 'Metot'

    def created_at_formatted(self, obj):
        """Tarih/saat Türkçe kısa format"""
        if obj.created_at:
            return obj.created_at.strftime('%d.%m.%Y %H:%M:%S')
        return '—'
    created_at_formatted.short_description = 'Tarih / Saat'

    def extra_data_formatted(self, obj):
        """Ek veriyi okunabilir blok olarak göster (detay sayfasında)"""
        from django.utils.html import format_html
        import json
        data = getattr(obj, 'extra_data', None) or {}
        if not data:
            return '—'
        try:
            text = json.dumps(data, indent=2, ensure_ascii=False)
        except Exception:
            text = str(data)
        return format_html('<pre style="background:#f8f9fa;padding:0.75rem;border-radius:6px;font-size:0.85rem;">{}</pre>', text)
    extra_data_formatted.short_description = 'Ek Veri (biçimlendirilmiş)'

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['title'] = 'Log Kayıtları'
        extra_context['admin_description'] = self.description
        return super().changelist_view(request, extra_context=extra_context)

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['title'] = 'Log Kaydı Detayı'
        return super().changeform_view(request, object_id, form_url, extra_context)


class SettingsAdminView:
    """Özel ayarlar admin view"""
    
    def settings_view(self, request):
        """Ana ayarlar sayfası"""
        if not request.user.is_superuser:
            messages.error(request, 'Bu sayfaya erişim yetkiniz yok.')
            return redirect('admin:index')
        
        site_settings = SiteSettings.load()
        user_roles = User.Roles.choices
        
        # Rol istatistikleri
        role_stats = {}
        for role_code, role_name in user_roles:
            role_stats[role_code] = User.objects.filter(role=role_code).count()
        
        context = {
            'site_settings': site_settings,
            'user_roles': user_roles,
            'role_stats': role_stats,
            'total_users': User.objects.count(),
            'has_site_settings': SiteSettings.objects.exists(),
        }
        
        return render(request, 'admin/settings.html', context)
    
    def get_urls(self):
        """Özel URL'leri ekle"""
        from django.urls import path
        urls = [
            path('settings/', self.admin_site.admin_view(self.settings_view), name='settings'),
        ]
        return urls


# Admin site'a özel view ekle
def get_admin_urls():
    """Admin URL'lerine ayarlar sayfasını ekle"""
    from django.urls import path
    from django.contrib import admin
    from django.shortcuts import render, redirect
    from django.contrib import messages
    from .models import SiteSettings
    from accounts.models import User
    
    def settings_view(request):
        if not request.user.is_superuser:
            messages.error(request, 'Bu sayfaya erişim yetkiniz yok.')
            return redirect('admin:index')
        
        from courses.models import Course, Notification
        
        site_settings = SiteSettings.load()
        user_roles = User.Roles.choices
        
        # Rol istatistikleri
        role_stats = {}
        for role_code, role_name in user_roles:
            role_stats[role_code] = User.objects.filter(role=role_code).count()
        
        # Ders istatistikleri
        courses_count = Course.objects.count()
        live_courses_count = Course.objects.filter(is_live=True).count()
        inactive_courses_count = courses_count - live_courses_count
        
        # Bildirim istatistikleri
        notifications_count = Notification.objects.count()
        unread_notifications_count = Notification.objects.filter(is_read=False).count()
        
        context = {
            'site_settings': site_settings,
            'user_roles': user_roles,
            'role_stats': role_stats,
            'total_users': User.objects.count(),
            'courses_count': courses_count,
            'live_courses_count': live_courses_count,
            'inactive_courses_count': inactive_courses_count,
            'notifications_count': notifications_count,
            'unread_notifications_count': unread_notifications_count,
            'has_site_settings': SiteSettings.objects.exists(),
            'opts': SiteSettings._meta,
            'has_view_permission': True,
            'has_add_permission': not SiteSettings.objects.exists(),
            'has_change_permission': True,
            'has_delete_permission': False,
        }
        
        return render(request, 'admin/settings.html', context)
    
    return [
        path('settings/', admin.site.admin_view(settings_view), name='settings'),
    ]

# Admin site'ın get_urls metodunu override et
original_get_urls = admin.site.get_urls

def custom_get_urls():
    urls = original_get_urls()
    custom_urls = get_admin_urls()
    return custom_urls + urls

admin.site.get_urls = custom_get_urls


# Admin site'ın get_app_list metodunu override et - Modelleri grupla
original_get_app_list = admin.site.get_app_list

def custom_get_app_list(request, app_label=None):
    """Modelleri grupla: Dersler, Sınavlar, Hesaplar, Ayarlar"""
    app_list = original_get_app_list(request, app_label)
    
    # Eğer app_label belirtilmişse, normal listeyi döndür
    if app_label:
        return app_list
    
    # Sınav modelleri
    exam_models = ['Exam', 'Question', 'Answer', 'ExamResult', 'StudentAnswer']
    
    # Ders modelleri
    course_models = ['Course', 'Enrollment', 'Attendance', 'CourseMaterial', 
                    'Semester', 'CurriculumCourse', 'CurriculumSchedule', 'Notification']
    
    # Hesaplar modelleri
    account_models = ['User', 'StudentProfile', 'PasswordResetCode', 'LoginCode', 'RegisterCode']
    
    # Ayarlar modelleri
    settings_models = ['SiteSettings', 'LogEntry']
    
    # Yeni gruplanmış app listesi
    grouped_app_list = []
    
    # Dersler grubu
    courses_app = None
    exams_app = None
    accounts_app = None
    settings_app = None
    
    for app in app_list:
        if app['app_label'] == 'courses':
            # Ders modellerini filtrele
            course_model_list = [m for m in app['models'] if m['object_name'] in course_models]
            if course_model_list:
                courses_app = {
                    'name': 'Dersler',
                    'app_label': 'courses',
                    'app_url': app['app_url'],
                    'has_module_perms': app['has_module_perms'],
                    'models': course_model_list
                }
            
            # Sınav modellerini filtrele
            exam_model_list = [m for m in app['models'] if m['object_name'] in exam_models]
            if exam_model_list:
                exams_app = {
                    'name': 'Sınavlar',
                    'app_label': 'exams',
                    'app_url': '#',  # Sınavlar için özel URL yok
                    'has_module_perms': app['has_module_perms'],
                    'models': exam_model_list
                }
        
        elif app['app_label'] == 'accounts':
            # Hesaplar modellerini filtrele
            account_model_list = [m for m in app['models'] if m['object_name'] in account_models]
            if account_model_list:
                accounts_app = {
                    'name': 'Hesaplar',
                    'app_label': 'accounts',
                    'app_url': app['app_url'],
                    'has_module_perms': app['has_module_perms'],
                    'models': account_model_list
                }
        
        elif app['app_label'] == 'ozal_online':
            # Ayarlar modellerini filtrele
            settings_model_list = [m for m in app['models'] if m['object_name'] in settings_models]
            if settings_model_list:
                settings_app = {
                    'name': 'Ayarlar',
                    'app_label': 'ozal_online',
                    'app_url': app['app_url'],
                    'has_module_perms': app['has_module_perms'],
                    'models': settings_model_list
                }
        
        # Diğer app'leri olduğu gibi ekle (auth, contenttypes, vb.)
        elif app['app_label'] not in ['courses', 'accounts', 'ozal_online']:
            grouped_app_list.append(app)
    
    # Grupları sırayla ekle
    if courses_app:
        grouped_app_list.append(courses_app)
    if exams_app:
        grouped_app_list.append(exams_app)
    if accounts_app:
        grouped_app_list.append(accounts_app)
    if settings_app:
        grouped_app_list.append(settings_app)
    
    return grouped_app_list

admin.site.get_app_list = custom_get_app_list
