"""
SMTP backend that reads email settings from SiteSettings at send time.
Böylece panelden yapılan e-posta ayarı değişiklikleri sunucu yeniden başlatılmadan uygulanır.
"""
import logging

from django.core.mail import get_connection, EmailMultiAlternatives
from django.core.mail.backends.smtp import EmailBackend as SMTPEmailBackend

logger = logging.getLogger(__name__)


def _get_site_email_config():
    """SiteSettings'ten SMTP ayarlarını yükle. Başarılıysa dict, yoksa None."""
    try:
        from ozal_online.models import SiteSettings
        s = SiteSettings.load()
        if not s.email_enabled:
            logger.warning("E-posta gönderimi atlandı: 'E-posta Aktif' kapalı.")
            return None
        host = (s.email_host or '').strip().lower()
        if not host:
            logger.warning("E-posta gönderimi atlandı: E-posta sunucusu boş.")
            return None
        user = (s.email_host_user or '').strip()
        password = (s.email_host_password or '').replace(' ', '').strip()
        if not user or not password:
            logger.warning("E-posta gönderimi atlandı: SMTP kullanıcı veya şifre boş.")
            return None
        port = int(s.email_port) if s.email_port else 587
        use_tls = bool(s.email_use_tls)
        use_ssl = (port == 465)
        if use_ssl:
            use_tls = False
        from_email = (s.email_from or s.email_host_user or user or '').strip() or user
        return {
            'host': host, 'port': port, 'username': user, 'password': password,
            'use_tls': use_tls, 'use_ssl': use_ssl, 'from_email': from_email,
        }
    except Exception as e:
        logger.exception("SiteSettings e-posta ayarları yüklenemedi: %s", e)
        return None


def send_site_mail(subject, plain_message, from_email, recipient_list, html_message=None, fail_silently=False):
    """
    Paneldeki Site Ayarları → E-posta bölümündeki gönderen hesabı kullanarak mail gönderir.
    Doğrulama kodları bu hesaptan alıcıya gider. Her çağrıda ayarlar veritabanından okunur.
    """
    config = _get_site_email_config()
    if not config:
        raise RuntimeError(
            "E-posta ayarları kapalı veya eksik. Site Ayarları → E-posta bölümünde "
            "'E-posta Aktif' işaretleyin, SMTP sunucu (smtp.gmail.com), kullanıcı adı ve şifre girin."
        )
    from_email = (from_email or config['from_email'] or config['username']).strip()
    if not from_email:
        raise RuntimeError("Gönderen e-posta adresi boş. Site Ayarları → E-posta bölümünde 'Gönderen E-posta' veya SMTP kullanıcı adını girin.")
    recipient_list = [r for r in recipient_list if r]
    if not recipient_list:
        raise ValueError("Alıcı e-posta listesi boş.")
    connection = get_connection(
        backend='django.core.mail.backends.smtp.EmailBackend',
        host=config['host'],
        port=config['port'],
        username=config['username'],
        password=config['password'],
        use_tls=config['use_tls'],
        use_ssl=config['use_ssl'],
        fail_silently=fail_silently,
    )
    msg = EmailMultiAlternatives(
        subject=subject,
        body=plain_message,
        from_email=from_email,
        to=recipient_list,
        connection=connection,
    )
    if html_message:
        msg.attach_alternative(html_message, 'text/html')
    try:
        msg.send(fail_silently=fail_silently)
    except Exception as e:
        logger.exception("send_site_mail hatası: %s", e)
        raise


def get_site_from_email():
    """SiteSettings'ten gönderen e-posta adresini döndürür."""
    config = _get_site_email_config()
    return config.get('from_email') if config else None


class SiteSettingsSMTPBackend(SMTPEmailBackend):
    """
    Her e-posta gönderiminde SiteSettings'ten SMTP ayarlarını okur.
    Panelden "E-posta Aktif" ve SMTP bilgileri güncellendiğinde yeniden başlatmaya gerek kalmaz.
    """

    def _load_site_email_config(self):
        """SiteSettings'ten e-posta ayarlarını yükle. Başarılıysa dict, yoksa None."""
        try:
            from ozal_online.models import SiteSettings
            s = SiteSettings.load()
            if not s.email_enabled:
                logger.warning("E-posta gönderimi atlandı: Site ayarlarında 'E-posta Aktif' kapalı.")
                return None
            host = (s.email_host or '').strip().lower()
            if not host:
                logger.warning("E-posta gönderimi atlandı: E-posta sunucusu (SMTP) boş.")
                return None
            user = (s.email_host_user or '').strip()
            # Gmail uygulama şifresi genelde "xxxx xxxx xxxx xxxx" şeklinde yapıştırılır; boşlukları kaldır
            password = (s.email_host_password or '').replace(' ', '').strip()
            if not user or not password:
                logger.warning("E-posta gönderimi atlandı: SMTP kullanıcı veya şifre boş.")
                return None
            port = int(s.email_port) if s.email_port else 587
            use_tls = bool(s.email_use_tls)
            # Port 465 genelde SSL, 587 TLS kullanır
            use_ssl = (port == 465)
            if use_ssl:
                use_tls = False
            return {
                'host': host,
                'port': port,
                'username': user,
                'password': password,
                'use_tls': use_tls,
                'use_ssl': use_ssl,
            }
        except Exception as e:
            logger.exception("SiteSettings e-posta ayarları yüklenemedi: %s", e)
            return None

    def open(self):
        if self.connection:
            return False

        config = self._load_site_email_config()
        if config:
            self.host = config['host']
            self.port = config['port']
            self.username = config['username']
            self.password = config['password']
            self.use_tls = config['use_tls']
            self.use_ssl = config['use_ssl']
        else:
            raise RuntimeError(
                "E-posta ayarları kapalı veya eksik. Site Ayarları → E-posta bölümünde "
                "'E-posta Aktif' işaretleyin, SMTP sunucu (smtp.gmail.com), kullanıcı adı ve şifre girin."
            )

        return super().open()
