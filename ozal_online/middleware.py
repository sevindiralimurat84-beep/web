"""
Rate limiting ve güvenlik middleware'leri
"""
from django.core.cache import cache
from django.http import HttpResponseForbidden
import re
import time
import traceback as tbmod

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
    - Sitedeki tüm istekleri (GET dahil) loglar
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self._panel_change_re = re.compile(r"^/yonetim/[^/]+/[^/]+/(add/|\d+/(change|delete)/)")

    def __call__(self, request):
        start_ts = time.monotonic()
        set_current_request(request)
        try:
            response = self.get_response(request)
        except Exception as exc:
            # İstisnaları da logla (log sistemi asla isteği bozmasın, ama exception'u tekrar yükselt)
            try:
                self._safe_log_request(request=request, response=None, start_ts=start_ts, exc=exc)
            except Exception:
                pass
            raise
        finally:
            # process_response aşaması bittiğinde temizle
            clear_current_request()

        try:
            self._safe_log_request(request=request, response=response, start_ts=start_ts, exc=None)
        except Exception:
            # Log sistemi hiçbir zaman isteği bozmasın
            pass

        return response

    @staticmethod
    def _redact_key(key: str) -> bool:
        k = (key or "").lower()
        return any(s in k for s in ("password", "pass", "token", "secret", "csrf", "session", "cookie", "authorization"))

    @classmethod
    def _sanitize_mapping(cls, data: dict, max_items: int = 200) -> dict:
        out = {}
        if not isinstance(data, dict):
            return out
        i = 0
        for k, v in data.items():
            if i >= max_items:
                out["__truncated__"] = True
                break
            i += 1
            key = str(k)[:120]
            if cls._redact_key(key):
                out[key] = "***REDACTED***"
                continue
            if isinstance(v, (list, tuple)):
                vals = []
                for item in v[:50]:
                    s = str(item)
                    vals.append((s[:300] + "…") if len(s) > 300 else s)
                out[key] = vals
            else:
                s = str(v)
                out[key] = (s[:300] + "…") if len(s) > 300 else s
        return out

    def _safe_log_request(self, request, response, start_ts: float, exc: Exception | None):
        """
        Tüm istekleri loglar (GET dahil).
        - Static/media gibi gürültülü yollar varsayılan olarak atlanır.
        - POST payload'ı maskeleyerek kaydedilir.
        """
        from ozal_online.models import LogEntry, SiteSettings

        settings_obj = SiteSettings.load()
        if not settings_obj.logging_enabled:
            return

        path = (request.path or "")[:500]
        if path.startswith("/static/") or path.startswith("/media/") or path == "/favicon.ico":
            return

        ua = get_user_agent(request)
        method = (request.method or "").upper()
        status_code = getattr(response, "status_code", 500)
        duration_ms = int((time.monotonic() - start_ts) * 1000)
        referer = (request.META.get("HTTP_REFERER") or "")[:500]
        content_type = (request.META.get("CONTENT_TYPE") or "")[:200]
        resp_ct = ""
        redirect_to = ""
        if response is not None:
            resp_ct = (response.get("Content-Type", "") or "")[:200]
            if 300 <= status_code < 400:
                redirect_to = (response.get("Location", "") or "")[:500]

        # query params
        try:
            query_dict = {k: request.GET.getlist(k) for k in request.GET.keys()}
        except Exception:
            query_dict = {}

        # payload (POST / etc.)
        payload = {}
        files_info = {}
        if method in ("POST", "PUT", "PATCH", "DELETE"):
            try:
                post_dict = {}
                if hasattr(request, "POST"):
                    post_dict = {k: request.POST.getlist(k) for k in request.POST.keys()}
                payload = self._sanitize_mapping(post_dict, max_items=400)
            except Exception:
                payload = {}
            try:
                if hasattr(request, "FILES") and request.FILES:
                    for k in list(request.FILES.keys())[:50]:
                        f = request.FILES.get(k)
                        if f is None:
                            continue
                        files_info[str(k)[:120]] = {
                            "name": (getattr(f, "name", "") or "")[:300],
                            "size": int(getattr(f, "size", 0) or 0),
                            "content_type": (getattr(f, "content_type", "") or "")[:120],
                        }
            except Exception:
                files_info = {}

        # Basit uzantı bilgisi (tıklanan dosya/endpoint gibi)
        ext = ""
        try:
            last = path.rsplit("/", 1)[-1]
            if "." in last:
                ext = last.rsplit(".", 1)[-1][:12].lower()
        except Exception:
            ext = ""

        user = getattr(request, "user", None)
        actor = user if (user and getattr(user, "is_authenticated", False)) else None

        extra = {
            "status_code": status_code,
            "duration_ms": duration_ms,
            "referer": referer,
            "content_type": content_type,
            "response_content_type": resp_ct,
            "redirect_to": redirect_to,
            "query": self._sanitize_mapping(query_dict, max_items=200),
            "payload": payload,
            "files": files_info,
            "path_ext": ext,
            "user_agent": ua,
        }

        if exc is not None:
            extra["exception"] = {
                "type": exc.__class__.__name__,
                "message": (str(exc) or "")[:500],
                "traceback": tbmod.format_exc()[-10000:],
            }

        # 1) Her isteği logla (GET dahil)
        detail_short = f"{method} {path} → {status_code} ({duration_ms}ms)"
        LogEntry.create_log(
            level=LogEntry.LogLevel.ERROR if exc is not None else LogEntry.LogLevel.INFO,
            message="REQUEST",
            module="http",
            user=actor,
            ip_address=get_client_ip(request),
            request_path=path,
            request_method=method,
            detail=detail_short,
            user_agent=ua,
            exception_type=(exc.__class__.__name__ if exc is not None else ""),
            traceback=(tbmod.format_exc()[-10000:] if exc is not None else ""),
            extra_data=extra,
        )

        # 2) Yönetim paneli değişikliklerini ayrıca logla (model/pk/action)
        if (
            path.startswith("/yonetim/")
            and method == "POST"
            and actor is not None
            and self._panel_change_re.match(path)
            and status_code in (200, 302)
        ):
            parts = path.strip("/").split("/")
            app_label = parts[1] if len(parts) > 1 else ""
            model_name = parts[2] if len(parts) > 2 else ""
            action, pk = "", None
            if len(parts) >= 4:
                if parts[3] == "add":
                    action = "add"
                elif len(parts) >= 5 and parts[4] in ("change", "delete"):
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
                user=actor,
                ip_address=get_client_ip(request),
                request_path=path,
                request_method=method,
                detail=detail_msg,
                user_agent=ua,
                extra_data={
                    "status_code": status_code,
                    "duration_ms": duration_ms,
                    "app_label": app_label,
                    "model_name": model_name,
                    "action": action or "add",
                    "pk": pk,
                    "post_keys": sorted(list(getattr(request, "POST", {}).keys()))[:200],
                    "referer": referer,
                },
            )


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

