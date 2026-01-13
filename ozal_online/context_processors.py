from accounts.models import User, StudentProfile
from courses.models import Course, Enrollment, CourseMaterial, Notification


def admin_stats(request):
    """Admin paneli için istatistikler"""
    if request.path.startswith('/admin/'):
        try:
            # Toplam öğrenci: role=STUDENT olan kullanıcılar
            total_students = User.objects.filter(role=User.Roles.STUDENT).count()
            
            return {
                'total_users': User.objects.count(),
                'total_courses': Course.objects.count(),
                'total_enrollments': Enrollment.objects.count(),
                'total_materials': CourseMaterial.objects.count(),
                'total_students': total_students,
                'total_teachers': User.objects.filter(role=User.Roles.TEACHER).count(),
                'total_notifications': Notification.objects.count(),
            }
        except Exception:
            return {
                'total_users': 0,
                'total_courses': 0,
                'total_enrollments': 0,
                'total_materials': 0,
                'total_students': 0,
                'total_teachers': 0,
                'total_notifications': 0,
            }
    return {}

