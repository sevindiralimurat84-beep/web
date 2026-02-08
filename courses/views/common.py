# courses.views.common — Ortak yardımcılar (view modülleri arasında paylaşılır)


def _safe_int(value, default=None):
    """GET/POST'tan gelen sayıyı güvenle int'e çevirir; geçersizse default döner (500 hatası önlenir)."""
    if value is None or (isinstance(value, str) and value.strip() == ''):
        return default
    try:
        return int(value)
    except (ValueError, TypeError):
        return default
