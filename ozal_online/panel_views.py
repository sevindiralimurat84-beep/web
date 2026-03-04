# Yönetim paneli view'ları - Django admin'den tamamen bağımsız

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.urls import reverse
from urllib.parse import urlencode
from django.views.decorators.csrf import csrf_protect
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.core.cache import cache
from django.apps import apps
from django.forms import modelform_factory
from django.http import Http404

from django.http import HttpResponseForbidden
from .panel_config import (
    PANEL_MENU,
    PANEL_LIST_DISPLAY,
    PANEL_FORM_EXCLUDE,
    PANEL_CUSTOM_FORMS,
    PANEL_READONLY_MODELS,
    PANEL_SINGLETON_MODELS,
    PANEL_SUPER_ADMIN_ONLY_MODELS,
    PANEL_NO_DELETE_MODELS,
    SITE_SETTINGS_SECTIONS,
)


def _safe_int(value, default=None):
    """GET/POST sayı değerini güvenle int'e çevirir (500 hatası önlenir)."""
    if value is None or (isinstance(value, str) and value.strip() == ''):
        return default
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def get_panel_menu(request):
    """Şablonda kullanılmak üzere menüyü döndürür; Süper Admin olmayan kullanıcılara 'Ayarlar' ve 'Hesaplar' gizlenir."""
    result = []
    for item in PANEL_MENU:
        if item.get('super_admin_only') and not getattr(request.user, 'is_superuser', False):
            continue
        new_item = dict(item)
        if 'items' in new_item:
            new_items = []
            for sub in new_item['items']:
                sub = dict(sub)
                if 'app_label' not in sub and 'model' in sub:
                    t = sub['model']
                    sub['app_label'] = t[0] if len(t) > 0 else ''
                    sub['model_name'] = t[1] if len(t) > 1 else ''
                new_items.append(sub)
            new_item['items'] = new_items
        result.append(new_item)
    return result


def can_access_panel_model(user, app_label, model_name):
    """Sadece Süper Admin Hesaplar ve Ayarlar modellerine erişebilir; Admin sadece Dersler/Sınavlar/Dashboard."""
    key = (app_label, model_name)
    if key in PANEL_SUPER_ADMIN_ONLY_MODELS:
        return user.is_superuser
    return True


def staff_required(view_func):
    """Sadece staff kullanıcılar erişebilir. Yetkisiz/giriş yapmamış kullanıcılar normal giriş sayfasına yönlendirilir."""
    decorator = user_passes_test(lambda u: u.is_authenticated and u.is_staff, login_url='/hesap/giris/')
    return login_required(decorator(view_func))


def panel_login_redirect(request):
    """Eski yönetim giriş URL'si: tek giriş ekranına (hesap/giris) yönlendirir; next=/yonetim/ ile."""
    next_url = request.GET.get('next', '/yonetim/')
    return redirect(reverse('login') + '?' + urlencode({'next': next_url}))


@csrf_protect
def panel_logout(request):
    """Yönetim paneli çıkış. Çıkış sonrası normal giriş sayfasına yönlendirir."""
    if request.method == 'POST':
        logout(request)
        return redirect('login')
    if request.method == 'GET':
        logout(request)
        return redirect('login')
    return redirect('login')


def get_model(app_label, model_name):
    """app_label ve model_name ile Model sınıfını döndürür."""
    try:
        return apps.get_model(app_label, model_name)
    except LookupError:
        return None


def get_list_display(app_label, model_name):
    """Liste sayfasında gösterilecek alanlar."""
    key = (app_label, model_name)
    return PANEL_LIST_DISPLAY.get(key, ['pk', '__str__'])


def get_form_exclude(app_label, model_name):
    """Formda hariç tutulacak alanlar."""
    key = (app_label, model_name)
    return list(PANEL_FORM_EXCLUDE.get(key, []))


def is_readonly_model(app_label, model_name):
    return (app_label, model_name) in PANEL_READONLY_MODELS


@staff_required
def dashboard(request):
    """Panel ana sayfa - özet kartlar ve menü. İstatistikler kısa TTL cache ile azaltılır."""
    from accounts.models import User
    from courses.models import Course, Enrollment, Exam, Notification

    cache_key = 'panel_dashboard_stats'
    cache_ttl = 60  # saniye
    stats = cache.get(cache_key)
    if stats is None:
        # Kullanıcı sayıları tek aggregate ile
        user_counts = User.objects.aggregate(
            total=Count('id'),
            teachers=Count('id', filter=Q(role='teacher')),
            students=Count('id', filter=Q(role__in=['student', 'guest'])),
        )
        total_users = user_counts['total'] or 0
        teachers_count = user_counts['teachers'] or 0
        students_count = user_counts['students'] or 0

        total_courses = Course.objects.count()
        total_enrollments = Enrollment.objects.filter(status='approved').count()
        total_exams = Exam.objects.count()
        unread_notifications = Notification.objects.filter(is_read=False).count()
        pending_enrollments = Enrollment.objects.filter(status='pending').count()

        stats = {
            'total_users': total_users,
            'teachers_count': teachers_count,
            'students_count': students_count,
            'total_courses': total_courses,
            'total_enrollments': total_enrollments,
            'total_exams': total_exams,
            'unread_notifications': unread_notifications,
            'pending_enrollments': pending_enrollments,
        }
        cache.set(cache_key, stats, cache_ttl)

    recent_courses = Course.objects.select_related('teacher', 'semester').order_by('-id')[:5]
    recent_enrollments = Enrollment.objects.select_related('user', 'course').order_by('-created_at')[:5]

    context = {
        'panel_menu': get_panel_menu(request),
        **stats,
        'recent_courses': recent_courses,
        'recent_enrollments': recent_enrollments,
        'page_title': 'Dashboard',
    }
    return render(request, 'yonetim/dashboard.html', context)


@staff_required
def settings_preview(request):
    """Site Ayarları'nın projede anlık okunduğunu test sayfası. Panelde değişiklik yapıp sayfayı yenileyin."""
    try:
        from ozal_online.models import SiteSettings
        s = SiteSettings.load()
        snapshot = {
            'site_name': s.site_name,
            'university_name': s.university_name,
            'platform_name': s.platform_name,
            'primary_color': s.primary_color,
            'secondary_color': s.secondary_color,
            'email_enabled': s.email_enabled,
            'email_host': s.email_host or '(boş)',
            'email_port': s.email_port,
            'email_host_user': (s.email_host_user or '')[:3] + '...' if (s.email_host_user or '').strip() else '(boş)',
            'email_configured': bool((s.email_host_password or '').strip()),
        }
        settings_pk = s.pk
    except Exception as e:
        snapshot = {'error': str(e)}
        settings_pk = None
    context = {
        'panel_menu': get_panel_menu(request),
        'snapshot': snapshot,
        'settings_pk': settings_pk,
        'page_title': 'Ayar önizleme (eşzamanlı test)',
    }
    return render(request, 'yonetim/settings_preview.html', context)


@staff_required
def model_list(request, app_label, model_name):
    """Model listesi - sayfalama ve ekle/düzenle linkleri."""
    Model = get_model(app_label, model_name)
    if not Model:
        raise Http404('Model bulunamadı')
    if not can_access_panel_model(request.user, app_label, model_name):
        return render(request, '403.html', {
            'message': 'Bu sayfaya sadece Süper Admin erişebilir.',
            'panel_menu': get_panel_menu(request),
        }, status=403)

    # SiteSettings singleton: tek kayıt varsa doğrudan düzenleme sayfasına yönlendir
    if app_label == 'ozal_online' and model_name == 'SiteSettings':
        from ozal_online.models import SiteSettings
        obj = SiteSettings.load()
        return redirect('yonetim:model_change', app_label=app_label, model_name=model_name, pk=obj.pk)

    list_display = get_list_display(app_label, model_name)
    # Gerçek alan adlarını kullan (__str__ -> __str__)
    ordering = getattr(Model._meta, 'ordering', None) or ['-pk']
    qs = Model.objects.all().order_by(*ordering) if isinstance(ordering, (list, tuple)) else Model.objects.order_by(ordering)

    # Arama: metin alanları, sayı (pk) ve tarih
    search_q = request.GET.get('q', '').strip()
    if search_q:
        from django.db.models import Q
        search_filters = Q()
        for field in Model._meta.get_fields():
            if not hasattr(field, 'get_internal_type'):
                continue
            ft = field.get_internal_type()
            if ft in ('CharField', 'TextField', 'EmailField'):
                search_filters |= Q(**{f'{field.name}__icontains': search_q})
            elif ft in ('IntegerField', 'PositiveIntegerField', 'PositiveSmallIntegerField', 'BigAutoField', 'AutoField') and search_q.isdigit():
                search_filters |= Q(**{field.name: int(search_q)})
            elif ft in ('DateField', 'DateTimeField') and search_q.isdigit() and len(search_q) == 4:
                search_filters |= Q(**{f'{field.name}__year': int(search_q)})
        try:
            pk_val = int(search_q)
            search_filters |= Q(pk=pk_val)
        except (ValueError, TypeError):
            pass
        qs = qs.filter(search_filters)

    per_page = 30 if search_q else 15
    paginator = Paginator(qs, per_page)
    page = _safe_int(request.GET.get('page'), 1)
    page_obj = paginator.get_page(page)

    # Tablo başlıkları ve satır hücreleri
    headers = []
    for field_name in list_display:
        if field_name == '__str__':
            headers.append(str(Model._meta.verbose_name))
        elif field_name == 'id':
            headers.append('ID')
        else:
            try:
                f = Model._meta.get_field(field_name)
                headers.append(f.verbose_name or field_name)
            except Exception:
                headers.append(field_name)

    def get_cell_value(obj, field_name):
        if field_name == '__str__':
            return str(obj)
        if field_name == 'id':
            return obj.pk
        try:
            f = Model._meta.get_field(field_name)
            val = getattr(obj, field_name)
            if val is None:
                return '—'
            if hasattr(f, 'choices') and f.choices:
                return getattr(obj, f'get_{field_name}_display', lambda: val)()
            # ForeignKey / OneToOne: show __str__ of related object
            if getattr(f, 'remote_field', None) and hasattr(val, 'pk'):
                return str(val)
            if isinstance(val, bool):
                return 'Evet' if val else 'Hayır'
            return val
        except Exception:
            v = getattr(obj, field_name, '—')
            return str(v) if v is not None else '—'

    rows = []
    for obj in page_obj:
        rows.append({
            'obj': obj,
            'cells': [get_cell_value(obj, fn) for fn in list_display],
        })

    can_add = not is_readonly_model(app_label, model_name) and (app_label, model_name) not in PANEL_SINGLETON_MODELS
    can_edit = not is_readonly_model(app_label, model_name)  # Log kayıtları vb. salt okunur, Düzenle gösterilmez
    can_delete = request.user.is_superuser and (app_label, model_name) not in PANEL_NO_DELETE_MODELS  # Log kayıtlarında Sil yok
    context = {
        'panel_menu': get_panel_menu(request),
        'model': Model,
        'model_meta': Model._meta,
        'list_display': list_display,
        'headers': headers,
        'rows': rows,
        'page_obj': page_obj,
        'search_q': search_q,
        'app_label': app_label,
        'model_name': model_name,
        'can_add': can_add,
        'can_edit': can_edit,
        'can_delete': can_delete,
        'page_title': f'{Model._meta.verbose_name_plural}',
        'per_page': per_page,
    }
    return render(request, 'yonetim/model_list.html', context)


def _get_model_form(Model, app_label, model_name):
    """ModelForm oluştur - özel form varsa onu, yoksa exclude ile modelform_factory."""
    key = (app_label, model_name)
    if key in PANEL_CUSTOM_FORMS:
        from django.utils.module_loading import import_string
        form_class = import_string(PANEL_CUSTOM_FORMS[key])
        return form_class
    exclude = get_form_exclude(app_label, model_name)
    return modelform_factory(Model, exclude=exclude)


def _apply_form_control(form):
    """Form alanlarına Bootstrap form-control sınıfı ekle."""
    for field in form.fields.values():
        if 'class' not in field.widget.attrs:
            field.widget.attrs['class'] = 'form-control'
        if field.widget.__class__.__name__ == 'CheckboxInput':
            field.widget.attrs['class'] = 'form-check-input'


@staff_required
def model_add(request, app_label, model_name):
    """Yeni kayıt ekleme formu."""
    Model = get_model(app_label, model_name)
    if not Model:
        raise Http404('Model bulunamadı')
    if not can_access_panel_model(request.user, app_label, model_name):
        return render(request, '403.html', {
            'message': 'Bu sayfaya sadece Süper Admin erişebilir.',
            'panel_menu': get_panel_menu(request),
        }, status=403)
    if is_readonly_model(app_label, model_name):
        messages.error(request, 'Bu model için ekleme yapılamaz.')
        return redirect('yonetim:model_list', app_label=app_label, model_name=model_name)
    # Singleton (örn. SiteSettings): ekleme yok, mevcut kayda yönlendir
    if (app_label, model_name) in PANEL_SINGLETON_MODELS:
        from ozal_online.models import SiteSettings
        if app_label == 'ozal_online' and model_name == 'SiteSettings':
            obj = SiteSettings.load()
            return redirect('yonetim:model_change', app_label=app_label, model_name=model_name, pk=obj.pk)

    ModelForm = _get_model_form(Model, app_label, model_name)
    form_kwargs = {}
    if (app_label, model_name) == ('accounts', 'StudentProfile'):
        form_kwargs['user'] = request.user
    if request.method == 'POST':
        form = ModelForm(request.POST, request.FILES, **form_kwargs)
        if form.is_valid():
            obj = form.save(commit=False)
            if hasattr(Model, 'created_by') and not getattr(obj, 'created_by_id', None):
                obj.created_by = request.user
            if hasattr(Model, 'uploaded_by') and not getattr(obj, 'uploaded_by_id', None):
                obj.uploaded_by = request.user
            # User model: şifre alanı formda yoksa unusable password ata
            if Model.__name__ == 'User' and not getattr(obj, 'password', None):
                obj.set_unusable_password()
            obj.save()
            if hasattr(form, 'save_m2m'):
                form.save_m2m()
            messages.success(request, 'Kayıt eklendi.')
            return redirect('yonetim:model_list', app_label=app_label, model_name=model_name)
    else:
        form = ModelForm(**form_kwargs)
    _apply_form_control(form)

    context = {
        'panel_menu': get_panel_menu(request),
        'model': Model,
        'model_meta': Model._meta,
        'form': form,
        'app_label': app_label,
        'model_name': model_name,
        'page_title': f'{Model._meta.verbose_name} Ekle',
    }
    if (app_label, model_name) == ('accounts', 'User') and 'responsible_departments' in form.fields:
        from accounts.forms import get_faculty_filter_for_departments
        faculty_choices, department_faculty_map = get_faculty_filter_for_departments()
        context['faculty_choices'] = faculty_choices
        context['department_faculty_map'] = department_faculty_map
        context['responsible_departments_display'] = []
    return render(request, 'yonetim/model_form.html', context)


@staff_required
def model_change(request, app_label, model_name, pk):
    """Kayıt düzenleme formu."""
    Model = get_model(app_label, model_name)
    if not Model:
        raise Http404('Model bulunamadı')
    if not can_access_panel_model(request.user, app_label, model_name):
        return render(request, '403.html', {
            'message': 'Bu sayfaya sadece Süper Admin erişebilir.',
            'panel_menu': get_panel_menu(request),
        }, status=403)
    if is_readonly_model(app_label, model_name):
        messages.error(request, 'Bu model düzenlenemez.')
        return redirect('yonetim:model_list', app_label=app_label, model_name=model_name)

    obj = get_object_or_404(Model, pk=pk)
    ModelForm = _get_model_form(Model, app_label, model_name)
    form_kwargs = {'instance': obj}
    if (app_label, model_name) == ('accounts', 'StudentProfile'):
        form_kwargs['user'] = request.user
    if request.method == 'POST':
        form = ModelForm(request.POST, request.FILES, **form_kwargs)
        if form.is_valid():
            form.save()
            messages.success(request, 'Kayıt güncellendi.')
            # Site Ayarları: aynı sayfada kal (liste yerine tekrar form göster)
            if app_label == 'ozal_online' and model_name == 'SiteSettings':
                return redirect('yonetim:model_change', app_label=app_label, model_name=model_name, pk=obj.pk)
            return redirect('yonetim:model_list', app_label=app_label, model_name=model_name)
        else:
            messages.error(request, 'Kayıt yapılamadı. Lütfen hataları düzeltin.')
    else:
        form = ModelForm(**form_kwargs)
    _apply_form_control(form)

    # Site Ayarları: bölüm menülü özel şablon
    if app_label == 'ozal_online' and model_name == 'SiteSettings':
        form_field_names = set(form.fields.keys())
        all_section_field_names = set()
        for sec in SITE_SETTINGS_SECTIONS:
            all_section_field_names.update(f for f in sec['fields'] if f in form_field_names)
        sections = []
        for sec in SITE_SETTINGS_SECTIONS:
            sec_fields = [f for f in sec['fields'] if f in form_field_names]
            if sec_fields:
                sections.append({
                    'key': sec['key'],
                    'label': sec['label'],
                    'icon': sec.get('icon', 'bi-gear'),
                    'fields': sec_fields,
                })
        # Formda olup hiçbir bölümde olmayan alanlar (kayıt kaybı olmasın diye)
        other_fields = sorted(form_field_names - all_section_field_names)
        if other_fields:
            sections.append({
                'key': '_other',
                'label': 'Diğer alanlar',
                'icon': 'bi-gear',
                'fields': other_fields,
            })
        context = {
            'panel_menu': get_panel_menu(request),
            'model': Model,
            'model_meta': Model._meta,
            'form': form,
            'object': obj,
            'app_label': app_label,
            'model_name': model_name,
            'page_title': 'Site Ayarları',
            'settings_sections': sections,
        }
        return render(request, 'yonetim/site_settings_form.html', context)

    context = {
        'panel_menu': get_panel_menu(request),
        'model': Model,
        'model_meta': Model._meta,
        'form': form,
        'object': obj,
        'app_label': app_label,
        'model_name': model_name,
        'page_title': str(obj),
    }
    if (app_label, model_name) == ('accounts', 'User') and 'responsible_departments' in form.fields:
        from accounts.forms import get_faculty_filter_for_departments
        faculty_choices, department_faculty_map = get_faculty_filter_for_departments()
        context['faculty_choices'] = faculty_choices
        context['department_faculty_map'] = department_faculty_map
        # Akademisyenin sorumlu olduğu bölümleri ayrı göstermek için (mevcut değerler)
        context['responsible_departments_display'] = list(getattr(obj, 'responsible_departments', None) or [])
    return render(request, 'yonetim/model_form.html', context)


@staff_required
def model_delete(request, app_label, model_name, pk):
    """Kayıt silme (POST ile onay). Kalıcı silme sadece Süper Admin tarafından yapılabilir."""
    Model = get_model(app_label, model_name)
    if not Model:
        raise Http404('Model bulunamadı')
    if is_readonly_model(app_label, model_name):
        messages.error(request, 'Bu modelden silme yapılamaz.')
        return redirect('yonetim:model_list', app_label=app_label, model_name=model_name)
    if not request.user.is_superuser:
        messages.error(request, 'Kalıcı silme işlemi sadece Süper Admin yetkisi ile yapılabilir.')
        return redirect('yonetim:model_list', app_label=app_label, model_name=model_name)

    obj = get_object_or_404(Model, pk=pk)
    if request.method == 'POST':
        obj.delete()
        messages.success(request, 'Kayıt silindi.')
        return redirect('yonetim:model_list', app_label=app_label, model_name=model_name)
    context = {
        'panel_menu': get_panel_menu(request),
        'object': obj,
        'app_label': app_label,
        'model_name': model_name,
        'page_title': 'Sil',
    }
    return render(request, 'yonetim/model_confirm_delete.html', context)


@staff_required
def bulk_add_teachers(request):
    """Toplu akademisyen ekleme: sadece yönetici (süper admin). E-posta listesi + sorumlu bölümler zorunlu."""
    if not request.user.is_superuser:
        return HttpResponseForbidden('Bu sayfaya sadece Süper Admin erişebilir.')
    from django import forms
    from accounts.models import User
    from accounts.forms import _all_department_choices_for_panel, get_faculty_filter_for_departments

    class BulkTeacherForm(forms.Form):
        emails = forms.CharField(
            label='E-posta listesi (her satıra bir e-posta; isteğe bağlı: email;Ad;Soyad)',
            widget=forms.Textarea(attrs={'class': 'form-control font-monospace', 'rows': 12, 'placeholder': 'akademisyen1@mtu.edu.tr\nakademisyen2@mtu.edu.tr;Ahmet;Yılmaz'}),
            help_text='Her satırda bir akademisyen. Sadece e-posta veya "e-posta;Ad;Soyad" formatında.'
        )
        responsible_departments = forms.MultipleChoiceField(
            label='Sorumlu bölümler (tüm eklenen akademisyenlere atanır)',
            choices=[],
            required=True,
            widget=forms.SelectMultiple(attrs={'class': 'form-select', 'size': 14}),
            help_text='Bu akademisyenler sadece seçtiğiniz bölümlerde ders açıp ödev verebilir. En az bir bölüm seçin. Ctrl (Windows/Linux) veya Cmd (Mac) ile birden fazla bölüm seçebilirsiniz.'
        )

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.fields['responsible_departments'].choices = _all_department_choices_for_panel()

    if request.method == 'POST':
        form = BulkTeacherForm(request.POST)
        if form.is_valid():
            departments = form.cleaned_data['responsible_departments']
            if not departments:
                form.add_error('responsible_departments', 'En az bir bölüm seçin.')
            else:
                raw = (form.cleaned_data['emails'] or '').strip()
                lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
                created = 0
                skipped = []
                for line in lines:
                    parts = [p.strip() for p in line.split(';', 2)]
                    email = (parts[0] or '').strip().lower()
                    if not email:
                        continue
                    email = User.objects.normalize_email(email)
                    if User.objects.filter(email__iexact=email).exists():
                        skipped.append(email)
                        continue
                    first_name = (parts[1] if len(parts) > 1 else '').strip() or email.split('@')[0]
                    last_name = (parts[2] if len(parts) > 2 else '').strip() or ''
                    user = User(
                        email=email,
                        first_name=first_name[:150],
                        last_name=last_name[:150],
                        role=User.Roles.TEACHER,
                        responsible_departments=list(departments),
                    )
                    user.set_unusable_password()
                    user.save()
                    created += 1
                if created:
                    messages.success(request, f'{created} akademisyen eklendi. Giriş için şifre sıfırlama kullanmaları gerekir.')
                if skipped:
                    messages.warning(request, f'Zaten kayıtlı oldukları için atlandı: {", ".join(skipped[:5])}{"..." if len(skipped) > 5 else ""}.')
                if not created and not skipped and lines:
                    messages.error(request, 'Geçerli e-posta satırı bulunamadı veya hepsi zaten kayıtlı.')
                elif created or skipped:
                    return redirect('yonetim:model_list', app_label='accounts', model_name='User')
    else:
        form = BulkTeacherForm()

    faculty_choices, department_faculty_map = get_faculty_filter_for_departments()
    context = {
        'panel_menu': get_panel_menu(request),
        'form': form,
        'page_title': 'Toplu Akademisyen Ekle',
        'faculty_choices': faculty_choices,
        'department_faculty_map': department_faculty_map,
    }
    return render(request, 'yonetim/bulk_add_teachers.html', context)
