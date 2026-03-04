# Yönetim paneli menü ve model yapılandırması (Django admin'den bağımsız)
# Site ayarları bölümleri ve alan listeleri için TEK KAYNAK: bu dosya.
# Panel formları, Site Ayarları sayfası ve ileride başka kullanımlar panel_config'ten beslenir.
# super_admin_only: True olan menüler sadece is_superuser (Süper Admin) kullanıcılara gösterilir.

PANEL_MENU = [
    {
        'key': 'dashboard',
        'label': 'Dashboard',
        'icon': 'bi-grid-1x2',
        'url_name': 'yonetim:dashboard',
    },
    {
        'key': 'dersler',
        'label': 'Dersler',
        'icon': 'bi-journal-bookmark',
        'items': [
            {'label': 'Dönemler', 'app_label': 'courses', 'model_name': 'Semester'},
            {'label': 'Müfredat Dersleri', 'app_label': 'courses', 'model_name': 'CurriculumCourse'},
            {'label': 'Ders Programları', 'app_label': 'courses', 'model_name': 'CurriculumSchedule'},
            {'label': 'Dersler', 'app_label': 'courses', 'model_name': 'Course'},
            {'label': 'Ders Duyuruları', 'app_label': 'courses', 'model_name': 'CourseAnnouncement'},
            {'label': 'Kayıtlar', 'app_label': 'courses', 'model_name': 'Enrollment'},
            {'label': 'Yoklama', 'app_label': 'courses', 'model_name': 'Attendance'},
            {'label': 'Materyaller', 'app_label': 'courses', 'model_name': 'CourseMaterial'},
            {'label': 'Ders Kayıtları', 'app_label': 'courses', 'model_name': 'CourseRecording'},
            {'label': 'Bildirimler', 'app_label': 'courses', 'model_name': 'Notification'},
            {'label': 'Ödevler', 'app_label': 'courses', 'model_name': 'Assignment'},
            {'label': 'Ödev Duyuruları', 'app_label': 'courses', 'model_name': 'AssignmentAnnouncement'},
            {'label': 'Ödev Materyalleri', 'app_label': 'courses', 'model_name': 'AssignmentMaterial'},
            {'label': 'Ödev Teslimleri', 'app_label': 'courses', 'model_name': 'AssignmentSubmission'},
            {'label': 'Ödev Teslim Dosyaları', 'app_label': 'courses', 'model_name': 'AssignmentSubmissionFile'},
            {'label': 'Materyal İndirme Kayıtları', 'app_label': 'courses', 'model_name': 'CourseMaterialDownload'},
            {'label': 'Ödev Materyali İndirme Kayıtları', 'app_label': 'courses', 'model_name': 'AssignmentMaterialDownload'},
        ],
    },
    {
        'key': 'sinavlar',
        'label': 'Sınavlar',
        'icon': 'bi-clipboard-check',
        'items': [
            {'label': 'Sınavlar', 'app_label': 'courses', 'model_name': 'Exam'},
            {'label': 'Sorular', 'app_label': 'courses', 'model_name': 'Question'},
            {'label': 'Cevaplar', 'app_label': 'courses', 'model_name': 'Answer'},
            {'label': 'Sınav Sonuçları', 'app_label': 'courses', 'model_name': 'ExamResult'},
            {'label': 'Öğrenci Cevapları', 'app_label': 'courses', 'model_name': 'StudentAnswer'},
        ],
    },
    {
        'key': 'hesaplar',
        'label': 'Hesaplar',
        'icon': 'bi-people',
        'super_admin_only': True,
        'items': [
            {'label': 'Kullanıcılar', 'app_label': 'accounts', 'model_name': 'User'},
            {'label': 'Toplu Akademisyen Ekle', 'url_name': 'yonetim:bulk_add_teachers', 'view_name': 'bulk_add_teachers'},
            {'label': 'Öğrenci Profilleri', 'app_label': 'accounts', 'model_name': 'StudentProfile'},
            {'label': 'Kayıt Kodları', 'app_label': 'accounts', 'model_name': 'RegisterCode'},
            {'label': 'Şifre Sıfırlama Kodları', 'app_label': 'accounts', 'model_name': 'PasswordResetCode'},
        ],
    },
    {
        'key': 'ayarlar',
        'label': 'Ayarlar',
        'icon': 'bi-gear',
        'super_admin_only': True,
        'items': [
            {'label': 'Site Ayarları', 'app_label': 'ozal_online', 'model_name': 'SiteSettings'},
            {'label': 'Ayar önizleme (eşzamanlı test)', 'url_name': 'yonetim:settings_preview', 'view_name': 'settings_preview'},
            {'label': 'Log Kayıtları', 'app_label': 'ozal_online', 'model_name': 'LogEntry'},
        ],
    },
]

# Süper Admin dışında erişim engellenecek (app_label, model_name) çiftleri
PANEL_SUPER_ADMIN_ONLY_MODELS = {
    ('accounts', 'User'),
    ('accounts', 'StudentProfile'),
    ('accounts', 'RegisterCode'),
    ('accounts', 'PasswordResetCode'),
    ('ozal_online', 'SiteSettings'),
    ('ozal_online', 'LogEntry'),
}

# Liste sayfasında gösterilecek alanlar (model key: (app, model) -> list_display)
PANEL_LIST_DISPLAY = {
    ('courses', 'Semester'): ['academic_year', 'period', 'id'],
    ('courses', 'CurriculumCourse'): ['name', 'code', 'faculty', 'department', 'grade', 'semester'],
    ('courses', 'CurriculumSchedule'): ['curriculum_course', 'day_of_week', 'start_time', 'end_time'],
    ('courses', 'Course'): ['id', 'name', 'code', 'teacher', 'course_date', 'schedule', 'allowed_faculty', 'allowed_department', 'allowed_grade'],
    ('courses', 'CourseAnnouncement'): ['course', 'title', 'created_by', 'created_at'],
    ('courses', 'Enrollment'): ['user', 'course', 'status', 'created_at'],
    ('courses', 'Attendance'): ['course', 'student', 'date', 'status'],
    ('courses', 'CourseMaterial'): ['title', 'course', 'material_type', 'uploaded_at'],
    ('courses', 'CourseRecording'): ['course', 'title', 'uploaded_by', 'uploaded_at'],
    ('courses', 'Notification'): ['user', 'message', 'is_read', 'created_at'],
    ('courses', 'Assignment'): ['title', 'course', 'created_by', 'start_date', 'end_date', 'created_at'],
    ('courses', 'AssignmentAnnouncement'): ['created_by', 'title', 'message', 'target_departments', 'target_grades', 'created_at'],
    ('courses', 'AssignmentMaterial'): ['assignment', 'title', 'uploaded_by', 'uploaded_at'],
    ('courses', 'AssignmentSubmission'): ['assignment', 'student', 'status', 'submitted_at', 'created_at'],
    ('courses', 'AssignmentSubmissionFile'): ['submission', 'file', 'uploaded_at'],
    ('courses', 'CourseMaterialDownload'): ['material', 'user', 'downloaded_at', 'ip_address'],
    ('courses', 'AssignmentMaterialDownload'): ['material', 'user', 'downloaded_at', 'ip_address'],
    ('courses', 'Exam'): ['title', 'course', 'total_questions', 'duration', 'passing_score', 'start_date', 'end_date', 'is_active'],
    ('courses', 'Question'): ['exam', 'order', 'points'],
    ('courses', 'Answer'): ['question', 'order', 'answer_text', 'is_correct'],
    ('courses', 'ExamResult'): ['student', 'exam', 'score', 'is_passed', 'completed_at'],
    ('courses', 'StudentAnswer'): ['exam_result', 'question', 'selected_answer', 'is_correct', 'answered_at'],
    ('accounts', 'User'): ['email', 'first_name', 'last_name', 'role', 'is_staff', 'is_active'],
    ('accounts', 'StudentProfile'): ['user', 'faculty', 'department', 'grade'],
    ('accounts', 'RegisterCode'): ['email', 'code', 'is_used', 'created_at', 'expires_at'],
    ('accounts', 'PasswordResetCode'): ['user', 'code', 'is_used', 'created_at', 'expires_at'],
    ('ozal_online', 'SiteSettings'): ['site_name', 'university_name'],
    ('ozal_online', 'LogEntry'): ['level', 'message', 'detail', 'module', 'user', 'ip_address', 'request_method', 'created_at'],
}

# Formda hariç tutulacak alanlar (readonly veya otomatik)
PANEL_FORM_EXCLUDE = {
    ('courses', 'Course'): ['code'],
    ('accounts', 'User'): ['password', 'last_login', 'date_joined'],
    ('ozal_online', 'LogEntry'): [],
}

# Kritik modellerde özel ModelForm (fakülte/bölüm/sınıf dropdown ve validasyon için).
PANEL_CUSTOM_FORMS = {
    ('accounts', 'User'): 'accounts.forms.PanelUserForm',
    ('accounts', 'StudentProfile'): 'accounts.forms.StudentProfileForm',
    ('courses', 'Course'): 'courses.panel_forms.CourseAdminForm',
    ('courses', 'CurriculumCourse'): 'courses.panel_forms.CurriculumCourseAdminForm',
    ('ozal_online', 'SiteSettings'): 'ozal_online.forms.SiteSettingsForm',
}

# Sadece listeleme (form yok)
PANEL_READONLY_MODELS = {
    ('ozal_online', 'LogEntry'),
}

# Silme butonu gösterilmesin (log kayıtları silinmez)
PANEL_NO_DELETE_MODELS = {
    ('ozal_online', 'LogEntry'),
    ('courses', 'CourseMaterialDownload'),
    ('courses', 'AssignmentMaterialDownload'),
}

# Tek kayıt (singleton) - Ekle butonu gösterilmez, list direkt change'e gider
PANEL_SINGLETON_MODELS = {
    ('ozal_online', 'SiteSettings'),
}

# Site Ayarları sayfasında bölümler (hamburger menü ile geçiş)
SITE_SETTINGS_SECTIONS = [
    {'key': 'site_info', 'label': 'Site Bilgileri', 'icon': 'bi-globe', 'fields': ['site_name', 'site_description', 'university_name', 'platform_name']},
    {'key': 'contact', 'label': 'İletişim', 'icon': 'bi-telephone', 'fields': ['contact_email', 'contact_phone', 'contact_address']},
    {'key': 'appearance', 'label': 'Görünüm ve Renkler', 'icon': 'bi-palette', 'fields': ['primary_color', 'secondary_color', 'accent_color', 'background_color', 'text_color', 'link_color', 'button_color']},
    {'key': 'logo', 'label': 'Logo ve İkonlar', 'icon': 'bi-image', 'fields': ['logo', 'logo_width', 'logo_height', 'favicon', 'apple_touch_icon', 'og_image']},
    {'key': 'typography', 'label': 'Tipografi', 'icon': 'bi-type', 'fields': ['font_family', 'heading_font', 'body_font_size', 'heading_font_size_h1', 'heading_font_size_h2', 'heading_font_size_h3']},
    {'key': 'layout', 'label': 'Layout ve Tema', 'icon': 'bi-layout-sidebar', 'fields': ['theme_mode', 'layout_width', 'sidebar_position', 'header_style', 'footer_style']},
    {'key': 'header_footer', 'label': 'Header ve Footer', 'icon': 'bi-window', 'fields': ['header_text', 'footer_text', 'footer_copyright', 'show_footer_links', 'footer_links']},
    {'key': 'url_seo', 'label': 'URL ve SEO', 'icon': 'bi-link-45deg', 'fields': ['site_url', 'canonical_url', 'robots_txt', 'sitemap_enabled']},
    {'key': 'cookie', 'label': 'Cookie ve GDPR', 'icon': 'bi-shield-check', 'fields': ['cookie_consent_enabled', 'cookie_consent_message', 'cookie_consent_button_text', 'privacy_policy_url', 'terms_of_service_url', 'gdpr_enabled']},
    {'key': 'recaptcha', 'label': 'ReCAPTCHA', 'icon': 'bi-robot', 'fields': ['recaptcha_enabled', 'recaptcha_site_key', 'recaptcha_secret_key']},
    {'key': 'registration', 'label': 'Kayıt ve Giriş', 'icon': 'bi-person-plus', 'fields': ['registration_enabled', 'registration_requires_verification', 'registration_auto_approve', 'login_with_email', 'login_with_username']},
    {'key': 'features', 'label': 'Özellik Bayrakları', 'icon': 'bi-flag', 'fields': ['feature_comments', 'feature_ratings', 'feature_search', 'feature_notifications', 'feature_messaging', 'feature_forum', 'feature_certificates', 'feature_badges', 'feature_gamification']},
    {'key': 'search', 'label': 'Arama', 'icon': 'bi-search', 'fields': ['search_enabled', 'search_min_length', 'search_results_per_page', 'enable_advanced_search']},
    {'key': 'comments', 'label': 'Yorumlar', 'icon': 'bi-chat', 'fields': ['comments_enabled', 'comments_require_approval', 'comments_per_page', 'allow_anonymous_comments']},
    {'key': 'email', 'label': 'E-posta', 'icon': 'bi-envelope', 'fields': ['email_enabled', 'email_host', 'email_port', 'email_use_tls', 'email_host_user', 'email_host_password', 'email_from']},
    {'key': 'security', 'label': 'Güvenlik', 'icon': 'bi-lock', 'fields': ['login_attempt_limit', 'session_timeout_minutes', 'two_factor_enabled', 'enable_security_headers', 'content_security_policy', 'x_frame_options', 'force_https', 'hsts_enabled', 'hsts_max_age']},
    {'key': 'access', 'label': 'IP ve Erişim', 'icon': 'bi-hdd-network', 'fields': ['ip_whitelist', 'ip_blacklist', 'rate_limit_enabled', 'rate_limit_per_minute']},
    {'key': 'log_ayarlari', 'label': 'Log Ayarları', 'icon': 'bi-journal-text', 'fields': ['logging_enabled', 'log_level', 'log_retention_count', 'log_auto_cleanup', 'error_reporting_enabled', 'error_reporting_email', 'sentry_dsn']},
    {'key': 'api_ayarlari', 'label': 'API Ayarları', 'icon': 'bi-key', 'fields': ['api_enabled', 'api_rate_limit', 'api_key']},
    {'key': 'performance', 'label': 'Performans', 'icon': 'bi-speedometer2', 'fields': ['performance_monitoring', 'enable_page_speed', 'enable_analytics', 'cache_enabled', 'cache_timeout_seconds', 'pagination_items_per_page']},
    {'key': 'cdn', 'label': 'CDN', 'icon': 'bi-cloud', 'fields': ['cdn_enabled', 'cdn_url', 'static_files_cdn', 'media_files_cdn']},
    {'key': 'google_meet', 'label': 'Google Meet', 'icon': 'bi-camera-video', 'fields': ['google_meet_enabled', 'google_meet_auto_create', 'google_use_service_account', 'google_service_account_json', 'google_calendar_id', 'google_credentials_file', 'google_token_file', 'google_oauth_redirect_uri']},
    {'key': 'notification', 'label': 'Bildirimler', 'icon': 'bi-bell', 'fields': ['notification_enabled', 'email_notifications']},
    {'key': 'general', 'label': 'Genel', 'icon': 'bi-gear', 'fields': ['maintenance_mode', 'maintenance_message', 'max_file_size_mb', 'allowed_file_types']},
    {'key': 'pages', 'label': 'Sayfalar', 'icon': 'bi-file-text', 'fields': ['about_page_content', 'contact_page_enabled', 'contact_form_enabled', 'contact_form_email', 'custom_page_1_title', 'custom_page_1_content', 'custom_page_1_url', 'custom_page_2_title', 'custom_page_2_content', 'custom_page_2_url']},
    {'key': 'widgets', 'label': 'Widgetlar', 'icon': 'bi-ui-checks', 'fields': ['show_breadcrumbs', 'show_sidebar', 'show_related_posts', 'show_share_buttons', 'show_print_button', 'show_back_to_top']},
    {'key': 'animations', 'label': 'Animasyonlar', 'icon': 'bi-magic', 'fields': ['enable_animations', 'animation_speed', 'enable_parallax', 'enable_lazy_loading']},
    {'key': 'mobile', 'label': 'Mobil', 'icon': 'bi-phone', 'fields': ['mobile_menu_style', 'mobile_friendly', 'responsive_breakpoints']},
    {'key': 'custom_code', 'label': 'Özel Kod', 'icon': 'bi-code-slash', 'fields': ['custom_css', 'custom_js_header', 'custom_js_footer', 'custom_html_header', 'custom_html_footer']},
    {'key': 'newsletter', 'label': 'Newsletter', 'icon': 'bi-mailbox', 'fields': ['newsletter_enabled', 'newsletter_provider', 'newsletter_api_key']},
]
