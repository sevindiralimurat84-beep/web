"""
Rate limiting ve güvenlik middleware'leri
"""
from django.core.cache import cache
from django.http import HttpResponseForbidden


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

