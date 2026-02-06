from __future__ import annotations

from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from ozal_online.audit import get_client_ip, get_user_agent
from ozal_online.models import LogEntry, SiteSettings


def _logging_enabled() -> bool:
    try:
        return bool(SiteSettings.load().logging_enabled)
    except Exception:
        return True


@receiver(user_logged_in)
def on_user_logged_in(sender, request, user, **kwargs):
    if not _logging_enabled():
        return
    email = getattr(user, "email", None) or ""
    role = getattr(user, "role", None)
    role_label = getattr(role, "label", str(role)) if role else ""
    LogEntry.create_log(
        level=LogEntry.LogLevel.INFO,
        message="LOGIN_SUCCESS",
        module="auth",
        user=user,
        ip_address=get_client_ip(request),
        request_path=getattr(request, "path", "") or "",
        request_method=getattr(request, "method", "") or "",
        detail=f"Giriş: {email}" + (f" ({role_label})" if role_label else ""),
        user_agent=get_user_agent(request),
        extra_data={
            "email": email,
            "role": str(role) if role else None,
            "user_agent": get_user_agent(request),
        },
    )


@receiver(user_logged_out)
def on_user_logged_out(sender, request, user, **kwargs):
    if not _logging_enabled():
        return
    email = ""
    if user and getattr(user, "is_authenticated", False):
        email = getattr(user, "email", None) or ""
    LogEntry.create_log(
        level=LogEntry.LogLevel.INFO,
        message="LOGOUT",
        module="auth",
        user=user if getattr(user, "is_authenticated", False) else None,
        ip_address=get_client_ip(request),
        request_path=getattr(request, "path", "") or "",
        request_method=getattr(request, "method", "") or "",
        detail=f"Çıkış: {email}" if email else "Çıkış yapıldı",
        user_agent=get_user_agent(request),
        extra_data={"user_agent": get_user_agent(request)},
    )


@receiver(user_login_failed)
def on_user_login_failed(sender, credentials, request, **kwargs):
    if not _logging_enabled():
        return
    attempted = None
    try:
        attempted = (credentials or {}).get("username") or (credentials or {}).get("email")
    except Exception:
        attempted = None
    detail = f"Denenen hesap: {attempted}" if attempted else "Denenen hesap bilinmiyor"
    req = request  # request bazen None olabilir (ör. authenticate() API'dan çağrılırsa)
    ip = get_client_ip(req) if req else None
    path = getattr(req, "path", "") or "" if req else ""
    method = getattr(req, "method", "") or "" if req else ""
    ua = get_user_agent(req) if req else ""

    LogEntry.create_log(
        level=LogEntry.LogLevel.WARNING,
        message="LOGIN_FAILED",
        module="auth",
        user=None,
        ip_address=ip,
        request_path=path,
        request_method=method,
        detail=detail,
        user_agent=ua,
        extra_data={"attempted": attempted, "user_agent": ua},
    )

