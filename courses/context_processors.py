def notifications(request):
    """Tüm sayfalarda okunmamış bildirim sayısını ve bildirimleri kullanılabilir yap"""
    if request.user.is_authenticated:
        unread_count = request.user.notifications.filter(is_read=False).count()
        recent_notifications = request.user.notifications.all().order_by('-created_at')[:10]
        return {
            'unread_notification_count': unread_count,
            'recent_notifications': recent_notifications
        }
    return {
        'unread_notification_count': 0,
        'recent_notifications': []
    }





