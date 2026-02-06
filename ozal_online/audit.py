from __future__ import annotations

import threading


_local = threading.local()


def set_current_request(request) -> None:
    _local.request = request


def get_current_request():
    return getattr(_local, "request", None)


def clear_current_request() -> None:
    if hasattr(_local, "request"):
        delattr(_local, "request")


def get_client_ip(request) -> str | None:
    if not request:
        return None
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def get_user_agent(request) -> str:
    if not request:
        return ""
    ua = request.META.get("HTTP_USER_AGENT", "") or ""
    # DB şişmesini engelle
    return ua[:500]

