from django.http import JsonResponse
from django.contrib.auth.decorators import user_passes_test
from accounts.models import User
from courses.models import Course, Enrollment, Notification


@user_passes_test(lambda u: u.is_superuser)
def admin_stats_api(request):
    """Admin paneli için istatistik API endpoint'i"""
    try:
        stats = {
            'total_users': User.objects.count(),
            'total_courses': Course.objects.count(),
            'total_enrollments': Enrollment.objects.count(),
            'total_notifications': Notification.objects.count(),
            'total_students': User.objects.filter(role=User.Roles.STUDENT).count(),
            'total_teachers': User.objects.filter(role=User.Roles.TEACHER).count(),
        }
        return JsonResponse(stats)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
