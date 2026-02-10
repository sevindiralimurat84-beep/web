"""
Site ayarları modeli
"""
from django.db import models
from django.utils.translation import gettext_lazy as _


class SiteSettings(models.Model):
    """Site genel ayarları (Singleton pattern)"""
    
    # Site Bilgileri
    site_name = models.CharField(_('Site Adı'), max_length=200, default='MTÜ Online Eğitim Platformu')
    site_description = models.TextField(_('Site Açıklaması'), blank=True)
    university_name = models.CharField(_('Üniversite Adı'), max_length=200, default='Malatya Turgut Özal Üniversitesi')
    platform_name = models.CharField(_('Platform Adı'), max_length=200, default='Online Eğitim Platformu')
    
    # İletişim Bilgileri
    contact_email = models.EmailField(_('İletişim E-postası'), blank=True)
    contact_phone = models.CharField(_('İletişim Telefonu'), max_length=20, blank=True)
    contact_address = models.TextField(_('Adres'), blank=True)
    
    # Görünüm ve Tasarım Ayarları
    primary_color = models.CharField(_('Ana Renk'), max_length=7, default='#0c2d5a', help_text='Hex renk kodu (örn: #0c2d5a)')
    secondary_color = models.CharField(_('İkincil Renk'), max_length=7, default='#0ea6c6', help_text='Hex renk kodu (örn: #0ea6c6)')
    accent_color = models.CharField(_('Vurgu Rengi'), max_length=7, default='#0ea6c6', help_text='Hex renk kodu')
    background_color = models.CharField(_('Arka Plan Rengi'), max_length=7, default='#ffffff', help_text='Hex renk kodu')
    text_color = models.CharField(_('Metin Rengi'), max_length=7, default='#333333', help_text='Hex renk kodu')
    link_color = models.CharField(_('Link Rengi'), max_length=7, default='#0ea6c6', help_text='Hex renk kodu')
    button_color = models.CharField(_('Buton Rengi'), max_length=7, default='#0c2d5a', help_text='Hex renk kodu')
    logo = models.FileField(_('Logo'), upload_to='settings/', blank=True, null=True, help_text='Logo dosyası (PNG, JPG, SVG)')
    logo_width = models.IntegerField(_('Logo Genişliği (px)'), default=150, help_text='Logo genişliği piksel cinsinden')
    logo_height = models.IntegerField(_('Logo Yüksekliği (px)'), default=50, help_text='Logo yüksekliği piksel cinsinden')
    favicon = models.FileField(_('Favicon'), upload_to='settings/', blank=True, null=True, help_text='Favicon dosyası (ICO, PNG)')
    apple_touch_icon = models.FileField(_('Apple Touch Icon'), upload_to='settings/', blank=True, null=True, help_text='iOS cihazlar için ikon')
    og_image = models.FileField(_('Open Graph Görseli'), upload_to='settings/', blank=True, null=True, help_text='Sosyal medya paylaşımları için görsel')
    
    # Tipografi Ayarları
    font_family = models.CharField(_('Font Ailesi'), max_length=200, default='Segoe UI, Tahoma, Geneva, Verdana, sans-serif', help_text='CSS font-family değeri')
    heading_font = models.CharField(_('Başlık Fontu'), max_length=200, blank=True, help_text='Başlıklar için özel font')
    body_font_size = models.CharField(_('Metin Boyutu'), max_length=20, default='1rem', help_text='CSS font-size değeri')
    heading_font_size_h1 = models.CharField(_('H1 Boyutu'), max_length=20, default='2.5rem', help_text='CSS font-size değeri')
    heading_font_size_h2 = models.CharField(_('H2 Boyutu'), max_length=20, default='2rem', help_text='CSS font-size değeri')
    heading_font_size_h3 = models.CharField(_('H3 Boyutu'), max_length=20, default='1.75rem', help_text='CSS font-size değeri')
    
    # Layout ve Tema Ayarları
    theme_mode = models.CharField(_('Tema Modu'), max_length=20, default='light', choices=[
        ('light', 'Açık Tema'),
        ('dark', 'Koyu Tema'),
        ('auto', 'Otomatik (Sistem)'),
    ])
    layout_width = models.CharField(_('Layout Genişliği'), max_length=20, default='container', choices=[
        ('container', 'Container (Sınırlı)'),
        ('container-fluid', 'Tam Genişlik'),
        ('custom', 'Özel'),
    ])
    sidebar_position = models.CharField(_('Sidebar Konumu'), max_length=20, default='right', choices=[
        ('left', 'Sol'),
        ('right', 'Sağ'),
        ('none', 'Yok'),
    ])
    header_style = models.CharField(_('Header Stili'), max_length=50, default='gradient', choices=[
        ('gradient', 'Gradient'),
        ('solid', 'Düz Renk'),
        ('transparent', 'Şeffaf'),
    ])
    footer_style = models.CharField(_('Footer Stili'), max_length=50, default='dark', choices=[
        ('light', 'Açık'),
        ('dark', 'Koyu'),
        ('gradient', 'Gradient'),
    ])
    
    # Header ve Footer Ayarları
    header_text = models.CharField(_('Header Metni'), max_length=200, blank=True, help_text='Header\'da gösterilecek ek metin')
    footer_text = models.TextField(_('Footer Metni'), blank=True, help_text='Footer\'da gösterilecek metin')
    footer_copyright = models.CharField(_('Copyright Metni'), max_length=200, default='© 2026 MTÜ Online Eğitim Platformu. Tüm hakları saklıdır.', help_text='Copyright bilgisi')
    show_footer_links = models.BooleanField(_('Footer Linklerini Göster'), default=True)
    footer_links = models.TextField(_('Footer Linkleri'), blank=True, help_text='JSON formatında footer linkleri')
    
    # Site URL ve Domain Ayarları
    site_url = models.URLField(_('Site URL'), blank=True, default='http://localhost:8000', help_text='Site ana URL\'si')
    canonical_url = models.URLField(_('Canonical URL'), blank=True, help_text='SEO için canonical URL')
    robots_txt = models.TextField(_('Robots.txt İçeriği'), blank=True, default='User-agent: *\nAllow: /', help_text='Robots.txt dosyası içeriği')
    sitemap_enabled = models.BooleanField(_('Sitemap Aktif'), default=True)
    
    # Cookie ve GDPR Ayarları
    cookie_consent_enabled = models.BooleanField(_('Cookie Onayı Aktif'), default=True)
    cookie_consent_message = models.TextField(_('Cookie Onay Mesajı'), blank=True, default='Bu web sitesi, deneyiminizi geliştirmek için çerezler kullanmaktadır.')
    cookie_consent_button_text = models.CharField(_('Cookie Onay Butonu'), max_length=50, default='Kabul Et')
    privacy_policy_url = models.URLField(_('Gizlilik Politikası URL'), blank=True)
    terms_of_service_url = models.URLField(_('Kullanım Şartları URL'), blank=True)
    gdpr_enabled = models.BooleanField(_('GDPR Uyumluluğu'), default=False)
    
    # ReCAPTCHA Ayarları
    recaptcha_enabled = models.BooleanField(_('ReCAPTCHA Aktif'), default=False)
    recaptcha_site_key = models.CharField(_('ReCAPTCHA Site Key'), max_length=200, blank=True)
    recaptcha_secret_key = models.CharField(_('ReCAPTCHA Secret Key'), max_length=200, blank=True)
    
    # Özel CSS ve JavaScript
    custom_css = models.TextField(_('Özel CSS'), blank=True, help_text='Site genelinde uygulanacak özel CSS')
    custom_js_header = models.TextField(_('Özel JavaScript (Header)'), blank=True, help_text='</head> etiketi öncesine eklenecek JavaScript')
    custom_js_footer = models.TextField(_('Özel JavaScript (Footer)'), blank=True, help_text='</body> etiketi öncesine eklenecek JavaScript')
    custom_html_header = models.TextField(_('Özel HTML (Header)'), blank=True, help_text='Header\'a eklenecek özel HTML')
    custom_html_footer = models.TextField(_('Özel HTML (Footer)'), blank=True, help_text='Footer\'a eklenecek özel HTML')
    
    # Kayıt ve Giriş Ayarları
    registration_enabled = models.BooleanField(_('Kayıt Aktif'), default=True)
    registration_requires_verification = models.BooleanField(_('Kayıt E-posta Doğrulama Gerektirir'), default=False)
    registration_auto_approve = models.BooleanField(_('Kayıt Otomatik Onay'), default=True)
    login_with_email = models.BooleanField(_('E-posta ile Giriş'), default=True)
    login_with_username = models.BooleanField(_('Kullanıcı Adı ile Giriş'), default=False)
    
    # Özellik Bayrakları (Feature Flags)
    feature_comments = models.BooleanField(_('Yorumlar Özelliği'), default=False)
    feature_ratings = models.BooleanField(_('Değerlendirme Özelliği'), default=True)
    feature_search = models.BooleanField(_('Arama Özelliği'), default=True)
    feature_notifications = models.BooleanField(_('Bildirimler Özelliği'), default=True)
    feature_messaging = models.BooleanField(_('Mesajlaşma Özelliği'), default=False)
    feature_forum = models.BooleanField(_('Forum Özelliği'), default=False)
    feature_certificates = models.BooleanField(_('Sertifika Özelliği'), default=False)
    feature_badges = models.BooleanField(_('Rozet Özelliği'), default=False)
    feature_gamification = models.BooleanField(_('Oyunlaştırma Özelliği'), default=False)
    
    # Arama ve Filtreleme
    search_enabled = models.BooleanField(_('Arama Aktif'), default=True)
    search_min_length = models.IntegerField(_('Minimum Arama Uzunluğu'), default=3)
    search_results_per_page = models.IntegerField(_('Arama Sonuçları Sayfa Başına'), default=20)
    enable_advanced_search = models.BooleanField(_('Gelişmiş Arama'), default=True)
    
    # Yorum ve Etkileşim
    comments_enabled = models.BooleanField(_('Yorumlar Aktif'), default=False)
    comments_require_approval = models.BooleanField(_('Yorumlar Onay Gerektirir'), default=True)
    comments_per_page = models.IntegerField(_('Yorumlar Sayfa Başına'), default=10)
    allow_anonymous_comments = models.BooleanField(_('Anonim Yorumlara İzin Ver'), default=False)
    
    # CDN ve Statik Dosya Ayarları
    cdn_enabled = models.BooleanField(_('CDN Aktif'), default=False)
    cdn_url = models.URLField(_('CDN URL'), blank=True, help_text='CDN temel URL\'si')
    static_files_cdn = models.BooleanField(_('Statik Dosyalar CDN\'den'), default=False)
    media_files_cdn = models.BooleanField(_('Medya Dosyaları CDN\'den'), default=False)
    
    # Logging ve Hata Raporlama
    logging_enabled = models.BooleanField(_('Logging Aktif'), default=True)
    log_level = models.CharField(_('Log Seviyesi'), max_length=20, default='INFO', choices=[
        ('DEBUG', 'DEBUG'),
        ('INFO', 'INFO'),
        ('WARNING', 'WARNING'),
        ('ERROR', 'ERROR'),
        ('CRITICAL', 'CRITICAL'),
    ])
    error_reporting_enabled = models.BooleanField(_('Hata Raporlama Aktif'), default=False)
    error_reporting_email = models.EmailField(_('Hata Raporlama E-postası'), blank=True)
    sentry_dsn = models.CharField(_('Sentry DSN'), max_length=500, blank=True, help_text='Sentry hata takibi için DSN')
    
    # Log Ayarları
    log_retention_count = models.IntegerField(_('Saklanacak Log Sayısı'), default=10000, help_text='Maksimum kaç log kaydı saklanacak (0 = sınırsız)')
    log_auto_cleanup = models.BooleanField(_('Otomatik Log Temizleme'), default=True, help_text='Ayar limitine ulaşıldığında eski logları otomatik sil')
    
    # Performans İzleme
    performance_monitoring = models.BooleanField(_('Performans İzleme'), default=False)
    enable_page_speed = models.BooleanField(_('Sayfa Hızı İzleme'), default=False)
    enable_analytics = models.BooleanField(_('Analytics Aktif'), default=True)
    
    # IP ve Erişim Kontrolü
    ip_whitelist = models.TextField(_('IP Whitelist'), blank=True, help_text='Virgülle ayrılmış IP adresleri')
    ip_blacklist = models.TextField(_('IP Blacklist'), blank=True, help_text='Virgülle ayrılmış IP adresleri')
    rate_limit_enabled = models.BooleanField(_('Rate Limiting Aktif'), default=True)
    rate_limit_per_minute = models.IntegerField(_('Dakika Başına İstek Limiti'), default=60)
    
    # Güvenlik Headers
    enable_security_headers = models.BooleanField(_('Güvenlik Header\'ları Aktif'), default=True)
    content_security_policy = models.TextField(_('Content Security Policy'), blank=True, help_text='CSP header içeriği')
    x_frame_options = models.CharField(_('X-Frame-Options'), max_length=50, default='SAMEORIGIN', choices=[
        ('DENY', 'DENY'),
        ('SAMEORIGIN', 'SAMEORIGIN'),
        ('ALLOW-FROM', 'ALLOW-FROM'),
    ])
    
    # SSL/TLS Ayarları
    force_https = models.BooleanField(_('HTTPS Zorunlu'), default=False)
    hsts_enabled = models.BooleanField(_('HSTS Aktif'), default=False)
    hsts_max_age = models.IntegerField(_('HSTS Max Age (Saniye)'), default=31536000)
    
    # Newsletter ve E-posta Listesi
    newsletter_enabled = models.BooleanField(_('Newsletter Aktif'), default=False)
    newsletter_provider = models.CharField(_('Newsletter Sağlayıcı'), max_length=50, blank=True, choices=[
        ('mailchimp', 'Mailchimp'),
        ('sendgrid', 'SendGrid'),
        ('custom', 'Özel'),
    ])
    newsletter_api_key = models.CharField(_('Newsletter API Key'), max_length=500, blank=True)
    
    # Hakkında ve İçerik Sayfaları
    about_page_content = models.TextField(_('Hakkında Sayfası İçeriği'), blank=True)
    contact_page_enabled = models.BooleanField(_('İletişim Sayfası Aktif'), default=True)
    contact_form_enabled = models.BooleanField(_('İletişim Formu Aktif'), default=True)
    contact_form_email = models.EmailField(_('İletişim Formu E-postası'), blank=True)
    
    # Özel Sayfalar
    custom_page_1_title = models.CharField(_('Özel Sayfa 1 Başlık'), max_length=200, blank=True)
    custom_page_1_content = models.TextField(_('Özel Sayfa 1 İçerik'), blank=True)
    custom_page_1_url = models.CharField(_('Özel Sayfa 1 URL'), max_length=200, blank=True)
    custom_page_2_title = models.CharField(_('Özel Sayfa 2 Başlık'), max_length=200, blank=True)
    custom_page_2_content = models.TextField(_('Özel Sayfa 2 İçerik'), blank=True)
    custom_page_2_url = models.CharField(_('Özel Sayfa 2 URL'), max_length=200, blank=True)
    
    # Widget ve Bileşen Ayarları
    show_breadcrumbs = models.BooleanField(_('Breadcrumb Göster'), default=True)
    show_sidebar = models.BooleanField(_('Sidebar Göster'), default=True)
    show_related_posts = models.BooleanField(_('İlgili İçerikler Göster'), default=True)
    show_share_buttons = models.BooleanField(_('Paylaş Butonları Göster'), default=True)
    show_print_button = models.BooleanField(_('Yazdır Butonu Göster'), default=False)
    show_back_to_top = models.BooleanField(_('Yukarı Çık Butonu Göster'), default=True)
    
    # Animasyon ve Efektler
    enable_animations = models.BooleanField(_('Animasyonlar Aktif'), default=True)
    animation_speed = models.CharField(_('Animasyon Hızı'), max_length=20, default='normal', choices=[
        ('slow', 'Yavaş'),
        ('normal', 'Normal'),
        ('fast', 'Hızlı'),
    ])
    enable_parallax = models.BooleanField(_('Parallax Efekti'), default=False)
    enable_lazy_loading = models.BooleanField(_('Lazy Loading'), default=True)
    
    # Mobil Uyumluluk
    mobile_menu_style = models.CharField(_('Mobil Menü Stili'), max_length=50, default='hamburger', choices=[
        ('hamburger', 'Hamburger Menü'),
        ('dropdown', 'Dropdown Menü'),
        ('fullscreen', 'Tam Ekran Menü'),
    ])
    mobile_friendly = models.BooleanField(_('Mobil Uyumlu'), default=True)
    responsive_breakpoints = models.CharField(_('Responsive Breakpoint\'ler'), max_length=200, default='768,992,1200', help_text='Virgülle ayrılmış piksel değerleri')
    
    # E-posta Ayarları
    email_enabled = models.BooleanField(_('E-posta Aktif'), default=False)
    email_host = models.CharField(_('E-posta Sunucusu'), max_length=255, blank=True)
    email_port = models.IntegerField(_('E-posta Portu'), default=587)
    email_use_tls = models.BooleanField(_('TLS Kullan'), default=True)
    email_host_user = models.CharField(_('E-posta Kullanıcı Adı'), max_length=255, blank=True)
    email_host_password = models.CharField(_('E-posta Şifresi'), max_length=255, blank=True)
    email_from = models.EmailField(_('Gönderen E-posta'), blank=True)
    
    # Genel Ayarlar
    maintenance_mode = models.BooleanField(_('Bakım Modu'), default=False, help_text='Aktif olduğunda site kullanıcılara kapalı olur')
    maintenance_message = models.TextField(_('Bakım Mesajı'), blank=True)
    max_file_size_mb = models.IntegerField(_('Maksimum Dosya Boyutu (MB)'), default=100)
    allowed_file_types = models.CharField(_('İzin Verilen Dosya Türleri'), max_length=255, default='pdf,mp4,avi,mov,doc,docx', help_text='Virgülle ayrılmış (örn: pdf,mp4,doc)')
    
    # Bildirim Ayarları
    notification_enabled = models.BooleanField(_('Bildirimler Aktif'), default=True)
    email_notifications = models.BooleanField(_('E-posta Bildirimleri'), default=False)
    
    # Google Meet Ayarları
    google_meet_enabled = models.BooleanField(_('Google Meet Aktif'), default=True)
    google_meet_auto_create = models.BooleanField(_('Otomatik Toplantı Oluştur'), default=True)
    # Otomatik bağlantı: Service Account kullan (OAuth / "Google\'a Bağlan" gerekmez)
    google_use_service_account = models.BooleanField(
        _('Otomatik bağlantı (Service Account)'),
        default=False,
        help_text='Açıksa OAuth yerine Service Account JSON kullanılır; "Google\'a Bağlan" gerekmez.'
    )
    google_service_account_json = models.TextField(
        _('Service Account JSON'),
        blank=True,
        help_text='Google Cloud Console\'dan indirilen Service Account anahtar JSON içeriği (tam yapıştırın). Otomatik bağlantı için kullanılır.'
    )
    google_calendar_id = models.CharField(
        _('Takvim ID / E-posta'),
        max_length=255,
        blank=True,
        help_text='Etkinliklerin oluşturulacağı takvim. Service Account kullanırken: Bu takvimin, Service Account e-postası (xxx@xxx.iam.gserviceaccount.com) ile paylaşılmış olması gerekir. Örn: your@email.com veya primary'
    )
    google_credentials_file = models.CharField(_('Google Credentials Dosya Yolu'), max_length=500, blank=True, default='credentials.json', help_text='Proje kökündeki dosya adı (örn. credentials.json veya client_secret_xxx.apps.googleusercontent.com.json). Boş bırakırsanız önce credentials.json, yoksa client_secret_*.json otomatik aranır.')
    google_token_file = models.CharField(_('Google Token Dosya Yolu'), max_length=500, blank=True, default='token.pickle', help_text='Proje kök dizinindeki token.pickle dosyasının yolu (OAuth kullanılıyorsa)')
    google_oauth_redirect_uri = models.URLField(_('Google OAuth Redirect URI'), blank=True, default='http://localhost:8000/oauth2callback/', help_text='OAuth yönlendirme URI\'si')
    
    # Güvenlik Ayarları
    login_attempt_limit = models.IntegerField(_('Maksimum Giriş Denemesi'), default=5)
    session_timeout_minutes = models.IntegerField(_('Oturum Süresi (Dakika)'), default=120)
    two_factor_enabled = models.BooleanField(_('İki Faktörlü Doğrulama'), default=False)
    
    # Performans Ayarları
    cache_enabled = models.BooleanField(_('Önbellek Aktif'), default=True)
    cache_timeout_seconds = models.IntegerField(_('Önbellek Süresi (Saniye)'), default=300)
    pagination_items_per_page = models.IntegerField(_('Sayfa Başına Öğe'), default=25)
    max_upload_size_mb = models.IntegerField(_('Maksimum Yükleme Boyutu (MB)'), default=100)
    
    # Sosyal Medya ve SEO
    facebook_url = models.URLField(_('Facebook URL'), blank=True)
    twitter_url = models.URLField(_('Twitter URL'), blank=True)
    instagram_url = models.URLField(_('Instagram URL'), blank=True)
    linkedin_url = models.URLField(_('LinkedIn URL'), blank=True)
    youtube_url = models.URLField(_('YouTube URL'), blank=True)
    meta_keywords = models.TextField(_('Meta Keywords'), blank=True, help_text='Virgülle ayrılmış anahtar kelimeler')
    meta_description = models.TextField(_('Meta Description'), blank=True, max_length=160)
    google_analytics_id = models.CharField(_('Google Analytics ID'), max_length=50, blank=True)
    
    # Ödeme ve Abonelik (Gelecek için)
    payment_enabled = models.BooleanField(_('Ödeme Sistemi Aktif'), default=False)
    payment_gateway = models.CharField(_('Ödeme Gateway'), max_length=50, blank=True, choices=[
        ('stripe', 'Stripe'),
        ('paypal', 'PayPal'),
        ('iyzico', 'İyzico'),
    ])
    subscription_enabled = models.BooleanField(_('Abonelik Sistemi Aktif'), default=False)
    
    # Ders Ayarları
    course_auto_approve = models.BooleanField(_('Ders Kayıtları Otomatik Onay'), default=False)
    course_max_students = models.IntegerField(_('Ders Başına Maksimum Öğrenci'), default=100, null=True, blank=True)
    course_min_students = models.IntegerField(_('Ders Başına Minimum Öğrenci'), default=1)
    allow_guest_enrollment = models.BooleanField(_('Misafir Öğrenci Kaydına İzin Ver'), default=True)
    course_rating_enabled = models.BooleanField(_('Ders Değerlendirme Aktif'), default=True)
    
    # Bildirim Şablonları
    email_welcome_enabled = models.BooleanField(_('Hoş Geldin E-postası'), default=True)
    email_course_reminder = models.BooleanField(_('Ders Hatırlatma E-postası'), default=True)
    email_reminder_hours_before = models.IntegerField(_('Hatırlatma Saati (Ders Öncesi)'), default=24)
    
    # API Ayarları
    api_enabled = models.BooleanField(_('API Aktif'), default=False)
    api_rate_limit = models.IntegerField(_('API Rate Limit (İstek/Dakika)'), default=100)
    api_key = models.CharField(_('API Anahtarı'), max_length=255, blank=True)
    
    # Yedekleme Ayarları
    backup_enabled = models.BooleanField(_('Otomatik Yedekleme'), default=False)
    backup_frequency = models.CharField(_('Yedekleme Sıklığı'), max_length=20, default='daily', choices=[
        ('daily', 'Günlük'),
        ('weekly', 'Haftalık'),
        ('monthly', 'Aylık'),
    ])
    backup_retention_days = models.IntegerField(_('Yedek Saklama Süresi (Gün)'), default=30)
    
    # Dil ve Bölge
    default_language = models.CharField(_('Varsayılan Dil'), max_length=10, default='tr', choices=[
        ('tr', 'Türkçe'),
        ('en', 'English'),
    ])
    timezone = models.CharField(_('Zaman Dilimi'), max_length=50, default='Europe/Istanbul')
    date_format = models.CharField(_('Tarih Formatı'), max_length=20, default='d.m.Y')
    time_format = models.CharField(_('Saat Formatı'), max_length=10, default='H:i')
    
    # Tarih ve Zaman
    created_at = models.DateTimeField(_('Oluşturulma'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Güncelleme'), auto_now=True)
    
    class Meta:
        verbose_name = _('Site Ayarları')
        verbose_name_plural = _('Site Ayarları')
    
    def __str__(self):
        return 'Site Ayarları'
    
    def save(self, *args, **kwargs):
        # Singleton pattern - sadece bir tane ayar objesi olabilir
        self.pk = 1
        super().save(*args, **kwargs)
        # Önbelleği temizle (context_processors.site_settings cache)
        try:
            from django.core.cache import cache
            cache.delete('site_settings_singleton')
        except Exception:
            pass
    
    @classmethod
    def load(cls):
        """Ayarları yükle, yoksa oluştur"""
        obj, created = cls.objects.get_or_create(pk=1)
        return obj


class LogEntry(models.Model):
    """Sistem log kayıtları"""

    class LogLevel(models.TextChoices):
        DEBUG = 'DEBUG', _('Hata Ayıklama')
        INFO = 'INFO', _('Bilgi')
        WARNING = 'WARNING', _('Uyarı')
        ERROR = 'ERROR', _('Hata')
        CRITICAL = 'CRITICAL', _('Kritik')

    level = models.CharField(_('Seviye'), max_length=10, choices=LogLevel.choices, default=LogLevel.INFO)
    message = models.TextField(_('Mesaj / Olay Kodu'))
    detail = models.CharField(_('Detay / Özet'), max_length=500, blank=True, help_text=_('Okunabilir kısa özet (örn: denenen e-posta, istek yolu)'))
    module = models.CharField(_('Modül'), max_length=100, blank=True, help_text=_('Log kaydının geldiği uygulama bölümü'))
    user = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_('Kullanıcı'), related_name='system_logs')
    ip_address = models.GenericIPAddressField(_('IP Adresi'), null=True, blank=True)
    request_path = models.CharField(_('İstek Yolu (URL)'), max_length=500, blank=True)
    request_method = models.CharField(_('HTTP Metodu'), max_length=10, blank=True)
    user_agent = models.CharField(_('Tarayıcı (User-Agent)'), max_length=500, blank=True)
    exception_type = models.CharField(_('Hata Türü'), max_length=200, blank=True)
    traceback = models.TextField(_('Hata İzleme (Traceback)'), blank=True)
    extra_data = models.JSONField(_('Ek Veri (JSON)'), default=dict, blank=True, help_text=_('Ek bilgiler (JSON)'))
    created_at = models.DateTimeField(_('Oluşturulma Tarihi'), auto_now_add=True)
    
    class Meta:
        verbose_name = _('Log Kaydı')
        verbose_name_plural = _('Log Kayıtları')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['level']),
            models.Index(fields=['module']),
        ]
    
    def __str__(self):
        return f"[{self.level}] {self.message[:50]} - {self.created_at.strftime('%Y-%m-%d %H:%M:%S')}"
    
    @classmethod
    def create_log(cls, level, message, module='', user=None, ip_address=None, request_path='',
                   request_method='', detail='', user_agent='', exception_type='', traceback='', extra_data=None):
        """Yeni log kaydı oluştur ve otomatik temizleme yap"""
        from .models import SiteSettings

        ed = extra_data or {}
        if not user_agent and isinstance(ed, dict):
            user_agent = ed.get('user_agent', '') or ''

        log_entry = cls.objects.create(
            level=level,
            message=message,
            detail=(detail or '')[:500],
            module=module,
            user=user,
            ip_address=ip_address,
            request_path=request_path,
            request_method=request_method,
            user_agent=(user_agent or '')[:500],
            exception_type=exception_type,
            traceback=traceback,
            extra_data=ed
        )
        
        # Otomatik temizleme kontrolü
        try:
            settings = SiteSettings.load()
            if settings.log_auto_cleanup and settings.log_retention_count > 0:
                total_logs = cls.objects.count()
                if total_logs > settings.log_retention_count:
                    # En eski logları sil
                    logs_to_delete = total_logs - settings.log_retention_count
                    old_logs = cls.objects.order_by('created_at')[:logs_to_delete]
                    old_log_ids = list(old_logs.values_list('id', flat=True))
                    cls.objects.filter(id__in=old_log_ids).delete()
        except Exception:
            # Ayarlar yüklenemezse sessizce devam et
            pass
        
        return log_entry


class DbMediaFile(models.Model):
    """Media dosyalarını veritabanında binary (BLOB) saklar."""

    name = models.CharField(_('Dosya Adı'), max_length=500, unique=True)
    content_type = models.CharField(_('Content-Type'), max_length=100, blank=True, default='application/octet-stream')
    size = models.PositiveIntegerField(_('Boyut (byte)'), default=0)
    data = models.BinaryField(_('Dosya İçeriği (Binary)'))
    created_at = models.DateTimeField(_('Oluşturulma'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Güncelleme'), auto_now=True)

    class Meta:
        verbose_name = _('DB Media Dosyası')
        verbose_name_plural = _('DB Media Dosyaları')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['-created_at']),
        ]

    def __str__(self) -> str:
        return self.name
