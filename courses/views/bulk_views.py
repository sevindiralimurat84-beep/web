# Toplu işlem view'ları — _monolith'ten re-export
from courses.views._monolith import (
    filter_curriculum_courses,
    bulk_create_courses,
    send_course_notifications,
)

__all__ = [
    'filter_curriculum_courses',
    'bulk_create_courses',
    'send_course_notifications',
]
