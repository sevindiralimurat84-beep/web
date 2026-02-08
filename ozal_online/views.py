from django.http import JsonResponse
from django.http import FileResponse, Http404
from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import redirect
from ozal_online.panel_views import staff_required
from django.contrib import messages
from django.conf import settings
from django.utils._os import safe_join
from django.core.exceptions import SuspiciousFileOperation
import os
import io
import pickle

from accounts.models import User
from courses.models import Course, Enrollment, Notification
from ozal_online.models import DbMediaFile, SiteSettings

# Google OAuth import'u sadece OAuth view'larında kullanılıyor (migrate çalışabilsin diye burada yok)
from ozal_online.models import LogEntry


def csrf_failure(request, reason="", template_name="403_csrf.html"):
    """CSRF doğrulama hatası için özel sayfa (Türkçe mesaj)."""
    from django.shortcuts import render
    return render(request, template_name, status=403)


@user_passes_test(lambda u: u.is_superuser)
def admin_stats_api(request):
    """Admin paneli için istatistik API endpoint'i"""
    try:
        from courses.models import Attendance
        from django.utils import timezone
        from datetime import timedelta
        
        # Son 24 saat için filtreleme
        last_24h = timezone.now() - timedelta(hours=24)
        
        stats = {
            'total_users': User.objects.count(),
            'total_courses': Course.objects.count(),
            'total_enrollments': Enrollment.objects.count(),
            'total_notifications': Notification.objects.count(),
            'total_students': User.objects.filter(role=User.Roles.STUDENT).count(),
            'total_teachers': User.objects.filter(role=User.Roles.TEACHER).count(),
            'total_attendances': Attendance.objects.count(),
            'live_courses': Course.objects.filter(is_live=True).count(),
        }
        return JsonResponse(stats)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def media_file(request, path: str):
    """
    MEDIA_URL altındaki dosyaları DB'den (binary) servis eder.
    Veri kaybını önlemek için DB'de yoksa disk'teki MEDIA_ROOT'tan fallback yapar.
    """
    normalized = (path or "").replace("\\", "/").lstrip("/")
    if not normalized:
        raise Http404()

    # 1) Önce DB'de var mı?
    db_obj = DbMediaFile.objects.filter(name=normalized).first()
    if db_obj:
        return FileResponse(
            io.BytesIO(db_obj.data),
            content_type=db_obj.content_type or "application/octet-stream",
        )

    # 2) Yoksa disk fallback (mevcut dosyalar için)
    try:
        full_path = safe_join(str(settings.MEDIA_ROOT), normalized)
    except SuspiciousFileOperation:
        raise Http404()

    if not os.path.exists(full_path) or not os.path.isfile(full_path):
        raise Http404()

    content_type = "application/octet-stream"
    with open(full_path, "rb") as f:
        return FileResponse(io.BytesIO(f.read()), content_type=content_type)


@staff_required
def google_oauth_start(request):
    """
    Google Calendar API için OAuth yetkilendirmesini başlatır.
    Google Cloud Console'da Authorized redirect URIs listesine
    SiteSettings.google_oauth_redirect_uri değeri birebir eklenmiş olmalı.
    """
    from google_auth_oauthlib.flow import Flow
    from courses.google_calendar_api import SCOPES, get_credentials_path

    site_settings = SiteSettings.load()
    credentials_file = get_credentials_path()
    redirect_uri = (site_settings.google_oauth_redirect_uri or "").strip()
    if not redirect_uri:
        messages.error(request, "Google yetkilendirme yönlendirme adresi (Redirect URI) boş olamaz.")
        return redirect("/yonetim/")

    if not credentials_file.exists():
        messages.error(request, f"Kimlik bilgisi dosyası bulunamadı: {credentials_file}. Proje köküne credentials.json veya client_secret_*.json koyun.")
        return redirect("/yonetim/")

    # Dev ortamında (localhost) OAuthlib HTTP redirect'i engeller.
    # Sadece DEBUG modunda insecure transport'a izin veriyoruz.
    if settings.DEBUG and redirect_uri.startswith(("http://localhost", "http://127.0.0.1")):
        os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

    flow = Flow.from_client_secrets_file(
        str(credentials_file),
        scopes=SCOPES,
        redirect_uri=redirect_uri,
    )
    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    request.session["google_oauth_state"] = state
    # Callback tarafında aynı redirect URI ile token exchange yapabilmek için sakla
    request.session["google_oauth_redirect_uri"] = redirect_uri
    return redirect(authorization_url)


@staff_required
def oauth2callback(request):
    """Google OAuth callback: code exchange yapar ve token.pickle üretir."""
    from google_auth_oauthlib.flow import Flow
    from courses.google_calendar_api import SCOPES, get_credentials_path, get_token_path

    site_settings = SiteSettings.load()
    credentials_file = get_credentials_path()
    token_file = get_token_path()
    redirect_uri = (request.session.get("google_oauth_redirect_uri") or site_settings.google_oauth_redirect_uri or "").strip()

    session_state = request.session.get("google_oauth_state")
    incoming_state = request.GET.get("state")
    # Bazı durumlarda (localhost/127 farkı, tarayıcı cookie politikaları vb.) session state taşınmayabilir.
    # Dev ortamında kullanıcı deneyimi için, session boşsa gelen state'i kabul ediyoruz.
    if not session_state and incoming_state:
        session_state = incoming_state
        request.session["google_oauth_state"] = incoming_state
    if not session_state:
        messages.error(request, "Yetkilendirme durumu bulunamadı. Lütfen 'Google’a Bağlan' ile işlemi yeniden başlatın.")
        return redirect("/yonetim/")
    if incoming_state and session_state != incoming_state:
        messages.error(request, "Yetkilendirme durumu uyuşmuyor. Lütfen 'Google’a Bağlan' ile işlemi yeniden başlatın.")
        return redirect("/yonetim/")

    if not credentials_file.exists():
        messages.error(request, f"Kimlik bilgisi dosyası bulunamadı: {credentials_file}")
        return redirect("/yonetim/")

    # Dev ortamında (localhost) OAuthlib HTTP redirect'i engeller.
    if settings.DEBUG and redirect_uri.startswith(("http://localhost", "http://127.0.0.1")):
        os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

    flow = Flow.from_client_secrets_file(
        str(credentials_file),
        scopes=SCOPES,
        state=session_state,
        redirect_uri=redirect_uri,
    )
    try:
        if "code" not in request.GET:
            messages.error(request, "Yetkilendirme geri dönüşünde 'code' parametresi yok. Lütfen tekrar deneyin.")
            return redirect("/yonetim/")
        flow.fetch_token(authorization_response=request.build_absolute_uri())
        creds = flow.credentials
        with open(token_file, "wb") as f:
            pickle.dump(creds, f)
        messages.success(request, "Google bağlantısı tamamlandı. Erişim bilgisi kaydedildi.")
    except Exception as e:
        messages.error(request, f"Yetkilendirme geri dönüş hatası: {e}")
    finally:
        # Tek kullanımlık state temizliği
        request.session.pop("google_oauth_state", None)
        request.session.pop("google_oauth_redirect_uri", None)

    # Yönetim paneli Site Ayarları sayfasına dön
    return redirect("/yonetim/ozal_online/SiteSettings/1/change/?section=api")


@staff_required
def admin_logs_latest_api(request):
    """Log kayıtları için en son kayıt bilgisini döner (dinamik refresh için)."""
    latest = LogEntry.objects.order_by("-id").values("id", "created_at").first()
    if not latest:
        return JsonResponse({"latest_id": None, "latest_created_at": None})
    return JsonResponse(
        {
            "latest_id": latest["id"],
            "latest_created_at": latest["created_at"].isoformat() if latest["created_at"] else None,
        }
    )
