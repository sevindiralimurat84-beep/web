# Bildirim ile ilgili view'lar — _monolith'ten re-export
from courses.views._monolith import (
    mark_notification_read,
    delete_notification,
    get_notifications,
    mark_all_notifications_read,
    delete_all_notifications,
)

__all__ = [
    'mark_notification_read',
    'delete_notification',
    'get_notifications',
    'mark_all_notifications_read',
    'delete_all_notifications',
]
