from django import template

register = template.Library()


@register.filter
def user_is_course_teacher(course, user):
    """Kullanıcı bu dersin (ana veya ek) akademisyeni mi?"""
    if not course or not user:
        return False
    return course.is_teacher(user)
