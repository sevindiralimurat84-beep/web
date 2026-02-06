def notifications(request):
    """Tüm sayfalarda okunmamış bildirim sayısını ve bildirimleri kullanılabilir yap (kısa TTL cache)."""
    if not request.user.is_authenticated:
        return {'unread_notification_count': 0, 'recent_notifications': []}
    from django.core.cache import cache
    cache_key = 'notifications_%s' % request.user.pk
    cache_ttl = 30  # saniye
    data = cache.get(cache_key)
    if data is not None:
        return data
    unread_count = request.user.notifications.filter(is_read=False).count()
    recent_notifications = request.user.notifications.all().order_by('-created_at')[:10]
    data = {
        'unread_notification_count': unread_count,
        'recent_notifications': recent_notifications
    }
    cache.set(cache_key, data, cache_ttl)
    return data





