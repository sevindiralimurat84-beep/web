"""
URL configuration for ozal_online project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from accounts.views import home
from ozal_online import panel_views
from ozal_online.views import admin_stats_api, media_file, google_oauth_start, oauth2callback, admin_logs_latest_api

urlpatterns = [
    path('', home, name='home'),
    path('yonetim/api/stats/', admin_stats_api, name='admin_stats_api'),
    path('yonetim/api/logs/latest/', admin_logs_latest_api, name='admin_logs_latest_api'),
    path('yonetim/', include('ozal_online.panel_urls')),
    path('admin/', RedirectView.as_view(url='/yonetim/', permanent=False)),
    path('admin/login/', RedirectView.as_view(url='/hesap/giris/?next=/yonetim/', permanent=False)),
    path('admin/logout/', panel_views.panel_logout, name='admin_logout_redirect'),
    # Media dosyaları: önce DB'den, yoksa disk'ten fallback
    path('media/<path:path>', media_file, name='media_file'),
    # Google OAuth (Calendar/Meet)
    path('google/oauth/start/', google_oauth_start, name='google_oauth_start'),
    path('oauth2callback/', oauth2callback, name='oauth2callback'),
    path('hesap/', include('accounts.urls')),
    path('kurs/', include('courses.urls')),
]

# Media files için URL yapılandırması
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
