"""
Rate limiting ve güvenlik middleware'leri
"""
from django.core.cache import cache
from django.http import HttpResponseForbidden
import re

from ozal_online.audit import set_current_request, clear_current_request, get_client_ip, get_user_agent


class RateLimitMiddleware:
    """
    Rate limiting middleware - Brute force koruması
    """
    def __init__(self, get_response):
        self.get_response = get_response
        # Rate limit ayarları - Daha esnek limitler
        self.max_requests = 20  # 1 dakika içinde maksimum istek
        self.window_seconds = 60  # 1 dakika

    def __call__(self, request):
        # Sadece login ve register sayfaları için rate limiting
        if request.path in ['/hesap/giris/', '/hesap/uye-ol/', '/hesap/kayit/']:
            if request.method == 'POST':
                # IP adresini al
                ip_address = self.get_client_ip(request)
                cache_key = f'rate_limit_{ip_address}'
                
                # Mevcut istek sayısını kontrol et
                request_count = cache.get(cache_key, 0)
                
                if request_count >= self.max_requests:
                    # Daha kullanıcı dostu hata mesajı
                    from django.http import JsonResponse
                    from django.template.loader import render_to_string
                    from django.conf import settings
                    
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'error': 'Çok fazla istek gönderdiniz. Lütfen 1 dakika sonra tekrar deneyin.'
                        }, status=429)
                    
                    # HTML response
                    html = f"""
                    <!DOCTYPE html>
                    <html>
                    <head>
                        <title>Çok Fazla İstek</title>
                        <meta charset="utf-8">
                        <meta name="viewport" content="width=device-width, initial-scale=1">
                        <style>
                            body {{
                                font-family: Arial, sans-serif;
                                display: flex;
                                justify-content: center;
                                align-items: center;
                                height: 100vh;
                                margin: 0;
                                background: linear-gradient(135deg, #0c2d5a 0%, #0ea6c6 100%);
                            }}
                            .container {{
                                background: white;
                                padding: 2rem;
                                border-radius: 10px;
                                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                                text-align: center;
                                max-width: 500px;
                            }}
                            h1 {{
                                color: #0c2d5a;
                                margin-bottom: 1rem;
                            }}
                            p {{
                                color: #666;
                                margin-bottom: 1.5rem;
                            }}
                            a {{
                                display: inline-block;
                                padding: 0.75rem 1.5rem;
                                background: linear-gradient(135deg, #0c2d5a 0%, #0ea6c6 100%);
                                color: white;
                                text-decoration: none;
                                border-radius: 5px;
                                margin-top: 1rem;
                            }}
                            a:hover {{
                                opacity: 0.9;
                            }}
                        </style>
                    </head>
                    <body>
                        <div class="container">
                            <h1>⏱️ Çok Fazla İstek</h1>
                            <p>Çok fazla istek gönderdiniz. Lütfen 1 dakika sonra tekrar deneyin.</p>
                            <p><small>Bu güvenlik önlemidir ve hesabınızı korumak içindir.</small></p>
                            <a href="/hesap/giris/">Giriş Sayfasına Dön</a>
                        </div>
                    </body>
                    </html>
                    """
                    return HttpResponseForbidden(html)
                
                # İstek sayısını artır
                cache.set(cache_key, request_count + 1, self.window_seconds)
        
        response = self.get_response(request)
        return response
    
    def get_client_ip(self, request):
        """Client IP adresini al"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class SecurityHeadersMiddleware:
    """
    Ek güvenlik başlıkları ekler
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        
        # Güvenlik başlıkları
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        return response


class AuditLogMiddleware:
    """
    İstek bazlı audit logging:
    - Thread-local içine request koyar (signal'lar request bilgisine erişebilsin)
    - Yönetim panelindeki kritik POST işlemlerini loglar
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self._panel_change_re = re.compile(r"^/yonetim/[^/]+/[^/]+/(add/|\d+/(change|delete)/)")

    def __call__(self, request):
        set_current_request(request)
        try:
            response = self.get_response(request)
        finally:
            # process_response aşaması bittiğinde temizle
            clear_current_request()

        try:
            from ozal_online.models import LogEntry, SiteSettings
            settings_obj = SiteSettings.load()
            if not settings_obj.logging_enabled:
                return response

            ua = get_user_agent(request)
            path = request.path or ""

            # 1) Yönetim paneli değişikliklerini logla (add/change/delete; model ve pk ile izlenebilir)
            if (
                path.startswith("/yonetim/")
                and request.method == "POST"
                and request.user.is_authenticated
                and self._panel_change_re.match(path)
                and response.status_code in (200, 302)
            ):
                parts = path.strip('/').split('/')
                app_label = parts[1] if len(parts) > 1 else ''
                model_name = parts[2] if len(parts) > 2 else ''
                action, pk = '', None
                if len(parts) >= 4:
                    if parts[3] == 'add':
                        action = 'add'
                    elif len(parts) >= 5 and parts[4] in ('change', 'delete'):
                        try:
                            pk = int(parts[3])
                            action = parts[4]
                        except (ValueError, IndexError):
                            pass
                detail_msg = f"{app_label}.{model_name}"
                if pk is not None:
                    detail_msg += f" pk={pk} action={action}"
                else:
                    detail_msg += f" action={action or 'add'}"
                LogEntry.create_log(
                    level=LogEntry.LogLevel.INFO,
                    message="PANEL_CHANGE",
                    module="yonetim",
                    user=request.user,
                    ip_address=get_client_ip(request),
                    request_path=path,
                    request_method=request.method,
                    detail=detail_msg,
                    user_agent=ua,
                    extra_data={
                        "status_code": response.status_code,
                        "user_agent": ua,
                        "app_label": app_label,
                        "model_name": model_name,
                        "action": action or "add",
                        "pk": pk,
                        "post_keys": sorted(list(request.POST.keys()))[:50],
                    },
                )
                return response

            # 2) Sitedeki tüm anlamlı istekleri logla (giriş/çıkış sinyallerle zaten loglanıyor; diğer POST/PUT/PATCH/DELETE)
            if request.method in ("POST", "PUT", "PATCH", "DELETE"):
                if path.startswith("/static/") or path.startswith("/media/") or path == "/favicon.ico":
                    return response
                user = getattr(request, "user", None)
                user_id = user.pk if (user and getattr(user, "is_authenticated", False)) else None
                detail_short = (path[:200] + "…") if len(path) > 200 else path
                LogEntry.create_log(
                    level=LogEntry.LogLevel.INFO,
                    message="SITE_ACTION",
                    module="site",
                    user=user if user_id else None,
                    ip_address=get_client_ip(request),
                    request_path=path[:500],
                    request_method=request.method,
                    detail=detail_short,
                    user_agent=ua,
                    extra_data={
                        "status_code": response.status_code,
                        "user_agent": ua,
                    },
                )
        except Exception:
            # Log sistemi hiçbir zaman isteği bozmasın
            pass

        return response


class AdminOnlyLoginMiddleware:
    """
    Eski /admin/ ve /admin/login/ adresleri yönetim paneline (/yonetim/) yönlendirilir.
    URL'deki redirect'lere ek olarak middleware ile de yakalanır.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        from django.shortcuts import redirect
        from urllib.parse import urlencode
        if path.startswith('/admin/login'):
            next_val = request.GET.get('next', '/yonetim/')
            return redirect('/hesap/giris/?' + urlencode({'next': next_val}))
        if request.method != 'GET' or not path.startswith('/admin') or not (request.user.is_authenticated and request.user.is_staff):
            return self.get_response(request)
        if path in ('/admin', '/admin/'):
            return redirect('/yonetim/')
        if path.startswith('/admin/logout'):
            return self.get_response(request)
        return redirect('/yonetim/')

