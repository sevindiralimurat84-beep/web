from accounts.models import User, StudentProfile
from courses.models import Course, Enrollment, CourseMaterial, Notification


def admin_stats(request):
    """Yönetim paneli için istatistikler (kısa süreli önbellek - onbinlerce kayıtta count() yükünü azaltır)"""
    if request.path.startswith('/yonetim/'):
        try:
            from django.core.cache import cache
            cache_key = 'admin_stats_counts'
            stats = cache.get(cache_key)
            if stats is None:
                total_students = User.objects.filter(role=User.Roles.STUDENT).count()
                stats = {
                    'total_users': User.objects.count(),
                    'total_courses': Course.objects.count(),
                    'total_enrollments': Enrollment.objects.count(),
                    'total_materials': CourseMaterial.objects.count(),
                    'total_students': total_students,
                    'total_teachers': User.objects.filter(role=User.Roles.TEACHER).count(),
                    'total_notifications': Notification.objects.count(),
                }
                cache.set(cache_key, stats, timeout=120)
            return stats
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


def site_settings(request):
    """Site ayarlarını template'lere ekle (kısa süreli önbellek - yük altında DB yükünü azaltır)"""
    try:
        from django.core.cache import cache
        from ozal_online.models import SiteSettings
        cache_key = 'site_settings_singleton'
        settings = cache.get(cache_key)
        if settings is None:
            settings = SiteSettings.load()
            cache.set(cache_key, settings, timeout=300)
        
        # Logo URL'sini hazırla
        site_logo = None
        if settings.logo:
            site_logo = settings.logo.url
        
        return {
            'site_settings': settings,
            'site_logo': site_logo,
            'university_name': settings.university_name,
            'platform_name': settings.platform_name,
            'site_name': settings.site_name,
            'primary_color': settings.primary_color,
            'secondary_color': settings.secondary_color,
            'accent_color': settings.accent_color,
            'background_color': settings.background_color,
            'text_color': settings.text_color,
            'link_color': settings.link_color,
            'button_color': settings.button_color,
            'font_family': settings.font_family,
        }
    except Exception:
        # Hata durumunda varsayılan değerler döndür (migrate edilmemiş olabilir)
        return {
            'site_settings': None,
            'site_logo': None,
            'university_name': 'Malatya Turgut Özal Üniversitesi',
            'platform_name': 'Online Eğitim Platformu',
            'site_name': 'MTÜ',
            'primary_color': '#0c2d5a',
            'secondary_color': '#0ea6c6',
            'accent_color': '#0ea6c6',
            'background_color': '#ffffff',
            'text_color': '#333333',
            'link_color': '#0ea6c6',
            'button_color': '#0c2d5a',
            'font_family': "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
        }


def panel_tab_preferences(request):
    """Kullanıcının son seçtiği panel sekmesini (Dersler/Takvim) tüm şablonlarda kullanmak için session'dan oku."""
    out = {}
    if hasattr(request, 'session'):
        out['preferred_teacher_tab'] = request.session.get('teacher_panel_tab', 'dersler')
        out['preferred_my_courses_tab'] = request.session.get('my_courses_tab', 'dersler')
    else:
        out['preferred_teacher_tab'] = 'dersler'
        out['preferred_my_courses_tab'] = 'dersler'
    return out

