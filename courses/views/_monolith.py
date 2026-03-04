from django import forms as django_forms
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.db.models import Count, Q
from django.http import Http404
from django.utils import timezone
from courses.models import Course, CourseCoTeacher, Enrollment, Notification, Attendance, CourseMaterial, CourseAnnouncement, Semester, CurriculumCourse, AssignmentAnnouncement
from courses.forms import CourseCreateForm, CourseMaterialForm, CourseMaterialEditForm, BulkCourseCreateForm
from courses.file_validators import validate_file_extension, validate_file_size, validate_file_content
from django.core.exceptions import ValidationError
from accounts.models import User, StudentProfile
from django.http import FileResponse, Http404, HttpResponse, HttpResponseForbidden, JsonResponse
from django.core.files.base import ContentFile
from django.conf import settings
from django.utils._os import safe_join
import os
import io
from datetime import datetime
from urllib.parse import quote
from zoneinfo import ZoneInfo
import logging

from courses.views.common import _safe_int

logger = logging.getLogger(__name__)


@login_required
def my_courses(request):
    from django.core.paginator import Paginator
    from django.db.models import Case, When, Value, IntegerField
    from django.utils import timezone
    from courses.templatetags.date_filters import is_course_time_passed
    
    # Sekme tercihi: GET'ten veya session'dan; kullanıcı seçimini session'da sakla
    tab_param = request.GET.get('tab')
    if tab_param in ('dersler', 'takvim'):
        request.session['my_courses_tab'] = tab_param
    active_my_courses_tab = request.session.get('my_courses_tab', 'dersler')
    if active_my_courses_tab not in ('dersler', 'takvim'):
        active_my_courses_tab = 'dersler'
    
    # Filtreleme kaldırıldı
    today = timezone.now().date()
    search_q = (request.GET.get('q') or '').strip()[:100]
    search_q_all = (request.GET.get('q_all') or '').strip()[:100]
    
    # Misafir öğrenci için özel görünüm
    is_guest_student = request.user.role == User.Roles.GUEST_STUDENT
    
    approved_courses = Course.objects.filter(
        enrollments__user=request.user, 
        enrollments__status=Enrollment.Status.APPROVED
    ).distinct().select_related('teacher')
    if search_q:
        approved_courses = approved_courses.filter(
            Q(name__icontains=search_q) | Q(code__icontains=search_q) |
            Q(teacher__first_name__icontains=search_q) | Q(teacher__last_name__icontains=search_q) |
            Q(teacher__email__icontains=search_q) | Q(allowed_faculty__icontains=search_q) |
            Q(allowed_department__icontains=search_q) | Q(schedule__icontains=search_q)
        )
    
    # Misafir öğrenci için tüm dersler (kayıtlı olmayanlar dahil)
    all_available_courses = None
    all_available_courses_page = None
    if is_guest_student:
        # Tüm oluşturulan dersler: course_date >= bugün veya tarih atanmamış (null); bitmiş dersler hariç
        all_available_courses = (
            Course.objects.all()
            .exclude(is_finished=True)
            .filter(Q(course_date__gte=today) | Q(course_date__isnull=True))
            .select_related('teacher')
        )
        if search_q_all:
            all_available_courses = all_available_courses.filter(
                Q(name__icontains=search_q_all) | Q(code__icontains=search_q_all) |
                Q(teacher__first_name__icontains=search_q_all) | Q(teacher__last_name__icontains=search_q_all) |
                Q(teacher__email__icontains=search_q_all) | Q(allowed_faculty__icontains=search_q_all) |
                Q(allowed_department__icontains=search_q_all) | Q(schedule__icontains=search_q_all)
            )
        all_available_courses = all_available_courses.order_by('-course_date', 'name')[:500]
        courses_list_all = list(all_available_courses)
        filtered_courses = [
            c for c in courses_list_all
            if not is_course_time_passed(c)
        ]
        
        approved_enrolled_course_ids = Enrollment.objects.filter(
            user=request.user,
            status=Enrollment.Status.APPROVED
        ).values_list('course_id', flat=True)
        filtered_courses = [c for c in filtered_courses if c.id not in approved_enrolled_course_ids]
        
        pending_enrollments = Enrollment.objects.filter(
            user=request.user,
            status=Enrollment.Status.PENDING
        ).select_related('course')
        pending_course_ids = {e.course_id: e for e in pending_enrollments}
        
        filtered_courses.sort(key=lambda x: (
            x.course_date if x.course_date else timezone.now().date(),
            x.name
        ), reverse=True)
        
        paginator_all = Paginator(filtered_courses, 10)
        page_number_all = _safe_int(request.GET.get('page_all'), 1)
        all_available_courses_page = paginator_all.get_page(page_number_all)
    
    all_courses = approved_courses
    
    courses = approved_courses.annotate(
        sort_order=Case(
            When(is_finished=True, then=Value(3)),
            When(course_date__lt=today, then=Value(2)),
            When(course_date__gte=today, then=Value(0)),
            When(course_date__isnull=True, then=Value(1)),
            default=Value(1),
            output_field=IntegerField(),
        )
    )
    
    courses = courses.order_by('sort_order', 'course_date', 'name')
    
    courses_list = list(courses)
    courses_to_move = []
    courses_to_keep = []
    
    for course in courses_list:
        if course.is_finished or is_course_time_passed(course):
            courses_to_move.append(course)
        else:
            courses_to_keep.append(course)
    
    courses = courses_to_keep + courses_to_move
    
    paginator = Paginator(courses, 10)
    page_number = _safe_int(request.GET.get('page'), 1)
    courses_page = paginator.get_page(page_number)
    
    notifications = request.user.notifications.order_by('-created_at')[:10]
    course_ids = []
    course_codes = []
    for notification in notifications:
        if '/ders-detay/' in notification.url:
            try:
                course_ids.append(int(notification.url.split('/ders-detay/')[1].rstrip('/')))
            except (ValueError, IndexError):
                pass
        elif 'Kod: ' in notification.message:
            try:
                code = notification.message.split('Kod: ')[1].strip()
                if code:
                    course_codes.append(code)
            except (IndexError, AttributeError):
                pass
    courses_by_id = {}
    courses_by_code = {}
    if course_ids:
        for c in Course.objects.filter(id__in=course_ids).only('id', 'name', 'code'):
            courses_by_id[c.id] = c
    if course_codes:
        for c in Course.objects.filter(code__in=course_codes).only('id', 'name', 'code'):
            courses_by_code[c.code] = c
    notifications_with_course = []
    for notification in notifications:
        course = None
        if '/ders-detay/' in notification.url:
            try:
                cid = int(notification.url.split('/ders-detay/')[1].rstrip('/'))
                course = courses_by_id.get(cid)
            except (ValueError, IndexError):
                pass
        elif 'Kod: ' in notification.message:
            try:
                code = notification.message.split('Kod: ')[1].strip()
                course = courses_by_code.get(code) if code else None
            except (IndexError, AttributeError):
                pass
        notifications_with_course.append({'notification': notification, 'course': course})
    
    # Takvim görünümü için ders listesi (kabul edilen dersler, veri kaybı yok - aynı courses listesi)
    # Takvim görünümü için ders listesi, sınavlar ve ödevler
    from courses.models import Exam, Assignment
    calendar_courses = []
    enrolled_course_ids = [c.id for c in courses]

    # 1. Dersleri Takvime Ekle
    for c in courses:
        calendar_courses.append({
            'id': c.id,
            'type': 'course',
            'name': c.name,
            'course_date': c.course_date.isoformat() if c.course_date else None,
            'schedule': c.schedule or '',
            'detail_url': reverse('course_detail', args=[c.id]),
        })

    # 2. Sınavları Takvime Ekle (Öğrencinin kayıtlı olduğu derslerin sınavları)
    exams = Exam.objects.filter(course_id__in=enrolled_course_ids).select_related('course')
    for exam in exams:
        calendar_courses.append({
            'id': exam.id,
            'type': 'exam',
            'name': exam.title,
            'course_date': exam.start_date.date().isoformat() if exam.start_date else None,
            'schedule': exam.start_date.strftime('%H:%M') if exam.start_date else '',
            'detail_url': reverse('take_exam', args=[exam.id]),
        })

    # 3. Ödevleri Takvime Ekle (Öğrencinin görebileceği hedefli veya ders bazlı ödevler)
    assignments_qs = Assignment.objects.filter(
        Q(course_id__in=enrolled_course_ids) | Q(course__isnull=True)
    ).select_related('course')
    for assign in assignments_qs:
        if _student_can_see_assignment(assign, request.user):
            calendar_courses.append({
                'id': assign.id,
                'type': 'assignment',
                'name': assign.title,
                'course_date': assign.end_date.date().isoformat() if assign.end_date else None,
                'schedule': assign.end_date.strftime('%H:%M') + ' Teslim',
                'detail_url': reverse('assignment_detail_student', args=[assign.id]),
            })
    
    return render(request, 'courses/my_courses.html', {
        'courses_page': courses_page,
        'notifications_with_course': notifications_with_course,
        'is_guest_student': is_guest_student,
        'all_available_courses_page': all_available_courses_page,
        'pending_course_ids': pending_course_ids if is_guest_student else {},
        'calendar_courses': calendar_courses,
        'search_q': search_q,
        'search_q_all': search_q_all,
        'active_my_courses_tab': active_my_courses_tab,
    })


@login_required
def teacher_panel(request):
    from django.core.paginator import Paginator
    
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    # Sekme tercihi: GET'ten veya session'dan; kullanıcı seçimini session'da sakla
    tab_param = request.GET.get('tab')
    if tab_param in ('dersler', 'takvim'):
        request.session['teacher_panel_tab'] = tab_param
    active_teacher_tab = request.session.get('teacher_panel_tab', 'dersler')
    if active_teacher_tab not in ('dersler', 'takvim'):
        active_teacher_tab = 'dersler'
    
    search_enroll = (request.GET.get('q_enroll') or '').strip()[:100]
    search_q = (request.GET.get('q') or '').strip()[:100]
    
    from django.db.models import Case, When, Value, IntegerField
    from django.utils import timezone
    from courses.templatetags.date_filters import is_course_time_passed

    # Ana veya ek akademisyen olduğu dersler
    teacher_courses_qs = Course.objects.filter(Q(teacher=request.user) | Q(co_teachers__user=request.user)).distinct()
    teacher_courses = list(teacher_courses_qs)
    passed_course_ids = [c.id for c in teacher_courses if is_course_time_passed(c)]
    if passed_course_ids:
        Enrollment.objects.filter(course_id__in=passed_course_ids, status=Enrollment.Status.PENDING).delete()

    today = timezone.now().date()

    courses = teacher_courses_qs.select_related('semester', 'curriculum_course').prefetch_related('enrollments')
    if search_q:
        courses = courses.filter(
            Q(name__icontains=search_q) | Q(code__icontains=search_q) |
            Q(allowed_faculty__icontains=search_q) | Q(allowed_department__icontains=search_q) |
            Q(schedule__icontains=search_q) |
            Q(teacher__first_name__icontains=search_q) | Q(teacher__last_name__icontains=search_q) |
            Q(teacher__email__icontains=search_q)
        )
    courses_list = list(courses)
    
    courses_with_stats = []
    courses_to_move = [] 
    
    for course in courses_list:
        enrollments_list = list(course.enrollments.all())
        approved_count = sum(1 for e in enrollments_list if e.status == Enrollment.Status.APPROVED)
        pending_count = sum(1 for e in enrollments_list if e.status == Enrollment.Status.PENDING)
        total_count = len(enrollments_list)
        
        course_data = {
            'course': course,
            'approved_students': approved_count,
            'pending_students': pending_count,
            'total_students': total_count,
        }
        
        if course.is_finished or is_course_time_passed(course):
            courses_to_move.append(course_data)
        else:
            courses_with_stats.append(course_data)
    
    courses_with_stats.sort(key=lambda x: (
        0 if x['course'].course_date and x['course'].course_date < today else 1 if x['course'].course_date else 2,
        x['course'].course_date or timezone.now().date(),
        x['course'].name
    ))
    
    courses_to_move.sort(key=lambda x: (
        x['course'].course_date or timezone.now().date(),
        x['course'].name
    ))
    
    courses_with_stats = courses_with_stats + courses_to_move
    
    paginator = Paginator(courses_with_stats, 10)
    page_number = _safe_int(request.GET.get('page'), 1)
    courses_page = paginator.get_page(page_number)

    pending_enrollments = Enrollment.objects.filter(
        Q(course__teacher=request.user) | Q(course__co_teachers__user=request.user),
        status=Enrollment.Status.PENDING
    ).select_related('course', 'user').order_by('-created_at').distinct()
    if search_enroll:
        pending_enrollments = pending_enrollments.filter(
            Q(user__first_name__icontains=search_enroll) | Q(user__last_name__icontains=search_enroll) |
            Q(user__email__icontains=search_enroll) | Q(course__name__icontains=search_enroll) |
            Q(course__code__icontains=search_enroll)
        )
    
    paginator_enrollments = Paginator(pending_enrollments, 25)
    page_number_enrollments = _safe_int(request.GET.get('page_enrollments'), 1)
    enrollments_page = paginator_enrollments.get_page(page_number_enrollments)

    # Takvim: ders, sınav, ödev (tarihe göre tek listede)
    from courses.models import Exam, Assignment
    calendar_events = []
    for item in courses_with_stats:
        c = item['course']
        if c.course_date:
            calendar_events.append({
                'type': 'course',
                'date': c.course_date.isoformat(),
                'title': c.name,
                'url': reverse('course_detail', args=[c.id]),
                'schedule': c.schedule or '',
                'label': 'Ders',
            })
    teacher_course_ids = [c['course'].id for c in courses_with_stats]
    exams = Exam.objects.filter(course_id__in=teacher_course_ids).select_related('course').order_by('start_date')
    for exam in exams:
        calendar_events.append({
            'type': 'exam',
            'date': exam.start_date.date().isoformat(),
            'title': exam.title,
            'url': reverse('exam_detail', args=[exam.id]),
            'course_name': exam.course.name,
            'label': 'Sınav',
        })
    assignments = Assignment.objects.filter(
        Q(course_id__in=teacher_course_ids) | Q(created_by=request.user)
    ).distinct().select_related('course').order_by('end_date')
    for assign in assignments:
        calendar_events.append({
            'type': 'assignment',
            'date': assign.end_date.date().isoformat(),
            'title': assign.title,
            'url': reverse('assignment_detail_teacher', args=[assign.id]),
            'course_name': assign.course.name if assign.course else 'Kişi bazlı',
            'label': 'Ödev (teslim)',
        })

    return render(request, 'courses/teacher_panel.html', {
        'courses_page': courses_page,
        'search_q': search_q,
        'search_enroll': search_enroll,
        'enrollments_page': enrollments_page,
        'calendar_events': calendar_events,
        'active_teacher_tab': active_teacher_tab,
    })


@login_required
def create_course(request):
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    if request.method == 'POST':
        form = CourseCreateForm(request.POST, request.FILES, user=request.user)
        if 'teacher' in form.fields:
            form.fields['teacher'].widget = django_forms.HiddenInput()
            form.initial['teacher'] = request.user.pk
        form.teacher = request.user
        if form.is_valid():
            # Inline materyalleri ders kaydedilmeden önce doğrula (veri kaybı ve güvensiz dosya önleme)
            materials_to_add = []
            validation_errors = []
            for key in request.POST.keys():
                if not key.startswith('material_title_'):
                    continue
                material_num = key.replace('material_title_', '')
                title = request.POST.get(f'material_title_{material_num}', '').strip()
                material_type = request.POST.get(f'material_type_{material_num}', '').strip()
                description = request.POST.get(f'material_description_{material_num}', '')
                file = request.FILES.get(f'material_file_{material_num}')
                if not title or not material_type or not file:
                    continue
                try:
                    validate_file_extension(file, material_type)
                    validate_file_size(file, material_type)
                    validate_file_content(file)
                    file.seek(0)
                    materials_to_add.append({
                        'title': title,
                        'material_type': material_type,
                        'description': description,
                        'file': file,
                    })
                except ValidationError as e:
                    validation_errors.append(f'Materyal "{title or material_num}": {str(e)}')
            if validation_errors:
                for err in validation_errors:
                    messages.error(request, err)
                all_departments = _departments_for_teacher(request.user)
                all_grades = [(i, f'{i}. Sınıf') for i in range(1, 7)]
                return render(request, 'courses/create_course.html', {
                    'form': form,
                    'all_departments': all_departments,
                    'all_grades': all_grades,
                })

            target_departments = request.POST.getlist('target_departments')
            target_grades = [int(x) for x in request.POST.getlist('target_grades') if x.isdigit()]
            if not target_departments and form.cleaned_data.get('allowed_department'):
                target_departments = [form.cleaned_data['allowed_department']]
            if not target_grades and form.cleaned_data.get('allowed_grade') is not None:
                target_grades = [form.cleaned_data['allowed_grade']]
            if not target_departments or not target_grades:
                form.add_error(None, 'En az bir bölüm ve bir sınıf seçiniz (tekli veya çoklu seçim alanlarından).')
                all_departments = _departments_for_teacher(request.user)
                all_grades = [(i, f'{i}. Sınıf') for i in range(1, 7)]
                return render(request, 'courses/create_course.html', {
                    'form': form,
                    'all_departments': all_departments,
                    'all_grades': all_grades,
                })
            if not _teacher_department_check(request.user, target_departments):
                form.add_error(None, 'Seçtiğiniz bölümlerden biri size atanmamış. Sadece sorumlu olduğunuz bölümleri seçebilirsiniz.')
                all_departments = _departments_for_teacher(request.user)
                all_grades = [(i, f'{i}. Sınıf') for i in range(1, 7)]
                return render(request, 'courses/create_course.html', {
                    'form': form,
                    'all_departments': all_departments,
                    'all_grades': all_grades,
                })
            course = form.save(commit=False)
            course.teacher = request.user
            course.target_departments = target_departments
            course.target_grades = target_grades
            if target_departments:
                course.allowed_department = target_departments[0]
                from courses.forms import CourseCreateForm as CCF
                for fac_code, dept_list in CCF.FACULTY_TO_DEPARTMENTS.items():
                    if any(d[0] == target_departments[0] for d in dept_list):
                        course.allowed_faculty = fac_code
                        break
            if target_grades:
                course.allowed_grade = target_grades[0]
            course.save()

            for m in materials_to_add:
                CourseMaterial.objects.create(
                    course=course,
                    title=m['title'],
                    material_type=m['material_type'],
                    file=m['file'],
                    description=m['description'],
                    uploaded_by=request.user
                )
            material_count = len(materials_to_add)
            if material_count > 0:
                messages.success(request, f'Ders başarıyla oluşturuldu! Ders kodu: {course.code}. {material_count} materyal eklendi.')
            else:
                messages.success(request, f'Ders başarıyla oluşturuldu! Ders kodu: {course.code}')
            return redirect('teacher_panel')
    else:
        form = CourseCreateForm(user=request.user)

    # Akademisyen panelinde teacher alanı gizli, otomatik giriş yapan kullanıcı
    if 'teacher' in form.fields:
        form.fields['teacher'].widget = django_forms.HiddenInput()
        form.initial['teacher'] = request.user.pk
    form.teacher = request.user
    all_departments = _departments_for_teacher(request.user)
    all_grades = [(i, f'{i}. Sınıf') for i in range(1, 7)]

    return render(request, 'courses/create_course.html', {
        'form': form,
        'all_departments': all_departments,
        'all_grades': all_grades,
    })


@login_required
def edit_course(request, course_id):
    """Ders düzenleme; sadece ders başlamadan önce. Ders başlangıç saati gelince düzenleme geçersiz olur. Ana veya ek akademisyen düzenleyebilir."""
    from courses.templatetags.date_filters import is_course_time_passed, is_course_start_time_reached
    course = get_object_or_404(Course, id=course_id)
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        messages.error(request, 'Bu dersi düzenleme yetkiniz yok.')
        return redirect('teacher_panel')
    if course.is_live or is_course_start_time_reached(course) or is_course_time_passed(course):
        messages.error(request, 'Ders başladıktan veya başlangıç saati geçtikten sonra düzenleme yapılamaz.')
        return redirect('teacher_panel')
    if request.method == 'POST':
        form = CourseCreateForm(request.POST, request.FILES, instance=course, user=request.user)
        if 'teacher' in form.fields:
            form.fields['teacher'].widget = django_forms.HiddenInput()
            form.initial['teacher'] = request.user.pk
        if form.is_valid():
            target_departments = request.POST.getlist('target_departments')
            target_grades = [int(x) for x in request.POST.getlist('target_grades') if x.isdigit()]
            if not target_departments and form.cleaned_data.get('allowed_department'):
                target_departments = [form.cleaned_data['allowed_department']]
            if not target_grades and form.cleaned_data.get('allowed_grade') is not None:
                target_grades = [form.cleaned_data['allowed_grade']]
            if not target_departments or not target_grades:
                form.add_error(None, 'En az bir bölüm ve bir sınıf seçiniz.')
                all_departments = _departments_for_teacher(request.user)
                all_grades = [(i, f'{i}. Sınıf') for i in range(1, 7)]
                return render(request, 'courses/edit_course.html', {
                    'form': form,
                    'course': course,
                    'all_departments': all_departments,
                    'all_grades': all_grades,
                })
            if not _teacher_department_check(request.user, target_departments):
                form.add_error(None, 'Seçtiğiniz bölümlerden biri size atanmamış. Sadece sorumlu olduğunuz bölümleri seçebilirsiniz.')
                all_departments = _departments_for_teacher(request.user)
                all_grades = [(i, f'{i}. Sınıf') for i in range(1, 7)]
                return render(request, 'courses/edit_course.html', {
                    'form': form,
                    'course': course,
                    'all_departments': all_departments,
                    'all_grades': all_grades,
                })
            original_teacher_id = course.teacher_id
            course = form.save(commit=False)
            course.teacher_id = original_teacher_id
            course.target_departments = target_departments
            course.target_grades = target_grades
            if target_departments:
                course.allowed_department = target_departments[0]
                from courses.forms import CourseCreateForm as CCF
                for fac_code, dept_list in CCF.FACULTY_TO_DEPARTMENTS.items():
                    if any(d[0] == target_departments[0] for d in dept_list):
                        course.allowed_faculty = fac_code
                        break
            if target_grades:
                course.allowed_grade = target_grades[0]
            course.save()
            for enr in Enrollment.objects.filter(course=course, status=Enrollment.Status.APPROVED).select_related('user'):
                Notification.objects.create(
                    user=enr.user,
                    message=f'"{course.name}" dersi güncellendi.',
                    url=f'/kurs/ders-detay/{course.id}/',
                )
            messages.success(request, 'Ders güncellendi; kayıtlı öğrencilere bildirim gönderildi.')
            return redirect('teacher_panel')
    else:
        form = CourseCreateForm(instance=course, user=request.user)
    if 'teacher' in form.fields:
        form.fields['teacher'].widget = django_forms.HiddenInput()
        form.initial['teacher'] = request.user.pk
    all_departments = _departments_for_teacher(request.user)
    all_grades = [(i, f'{i}. Sınıf') for i in range(1, 7)]
    return render(request, 'courses/edit_course.html', {
        'form': form,
        'course': course,
        'all_departments': all_departments,
        'all_grades': all_grades,
    })


@login_required
def course_announcements(request, course_id):
    """Ders duyuruları listesi (akademisyen: yönetim, öğrenci: görüntüleme)."""
    course = get_object_or_404(Course, id=course_id)
    is_teacher = request.user.role == User.Roles.TEACHER and course.is_teacher(request.user)
    can_view = is_teacher or (
        request.user.role in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]
        and Enrollment.objects.filter(user=request.user, course=course, status=Enrollment.Status.APPROVED).exists()
    )
    if not can_view:
        messages.error(request, 'Bu sayfaya erişim yetkiniz yok.')
        return redirect('my_courses')
    announcements = CourseAnnouncement.objects.filter(course=course).select_related('created_by').order_by('-created_at')
    return render(request, 'courses/course_announcements.html', {
        'course': course,
        'announcements': announcements,
        'is_teacher': is_teacher,
    })


@login_required
def course_announcement_create(request, course_id):
    """Ders duyurusu oluştur; kayıtlı öğrencilere bildirim düşer."""
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    if request.method == 'POST':
        title = (request.POST.get('title') or '').strip()
        message = (request.POST.get('message') or '').strip()
        if title and message:
            ann = CourseAnnouncement.objects.create(course=course, title=title, message=message, created_by=request.user)
            for enr in Enrollment.objects.filter(course=course, status=Enrollment.Status.APPROVED).select_related('user'):
                Notification.objects.create(
                    user=enr.user,
                    message=f'[{course.name}] {title}',
                    url=f'/kurs/ders-detay/{course.id}/#duyurular',
                )
            messages.success(request, 'Duyuru yayımlandı; öğrencilere bildirim gönderildi.')
            return redirect('course_announcements', course_id=course_id)
        messages.error(request, 'Başlık ve içerik gerekli.')
    return render(request, 'courses/course_announcement_create.html', {'course': course})


def _all_departments_flat():
    from courses.forms import CourseCreateForm
    result = []
    for dept_list in CourseCreateForm.FACULTY_TO_DEPARTMENTS.values():
        for value, label in dept_list:
            result.append((value, label))
    return result


def _departments_for_teacher(user):
    """Akademisyenin görebileceği bölüm listesi: responsible_departments doluysa sadece onlar, boşsa tümü (geriye dönük uyum)."""
    all_depts = _all_departments_flat()
    if user.role != User.Roles.TEACHER:
        return all_depts
    resp = getattr(user, 'responsible_departments', None) or []
    if not resp:
        return all_depts
    allowed = set(resp)
    return [(v, l) for v, l in all_depts if v in allowed]


def _teacher_department_check(user, selected_departments):
    """Seçilen bölümler akademisyenin sorumlu bölümleri içinde mi? Boş responsible_departments = hepsi geçerli."""
    if user.role != User.Roles.TEACHER:
        return True
    resp = getattr(user, 'responsible_departments', None) or []
    if not resp:
        return True
    allowed = set(resp)
    return all(d in allowed for d in selected_departments)


@login_required
def bulk_announcement(request):
    """Toplu duyuru: birden fazla bölüm ve sınıf seçilir, seçilen öğrencilere bildirim gider."""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    all_departments = _departments_for_teacher(request.user)
    all_grades = [(i, f'{i}. Sınıf') for i in range(1, 7)]  # 1-6
    if request.method == 'POST':
        departments = request.POST.getlist('departments')
        grades = [int(x) for x in request.POST.getlist('grades') if x.isdigit()]
        message = (request.POST.get('message') or '').strip()
        if not message:
            messages.error(request, 'Duyuru metni gerekli.')
            return render(request, 'courses/bulk_announcement.html', {
                'course': None, 'all_departments': all_departments, 'all_grades': all_grades,
            })
        if not departments and not grades:
            messages.error(request, 'En az bir bölüm veya sınıf seçin.')
            return render(request, 'courses/bulk_announcement.html', {
                'course': None, 'all_departments': all_departments, 'all_grades': all_grades,
            })
        if not _teacher_department_check(request.user, departments):
            messages.error(request, 'Seçtiğiniz bölümlerden biri size atanmamış. Sadece sorumlu olduğunuz bölümleri seçebilirsiniz.')
            return render(request, 'courses/bulk_announcement.html', {
                'course': None, 'all_departments': all_departments, 'all_grades': all_grades,
            })
        qs = User.objects.filter(role__in=[User.Roles.STUDENT, User.Roles.GUEST_STUDENT])
        try:
            qs = qs.filter(profile__isnull=False)
            if departments:
                qs = qs.filter(profile__department__in=departments)
            if grades:
                qs = qs.filter(profile__grade__in=grades)
            users = list(qs.distinct())
        except Exception as e:
            logger.warning("Toplu duyuru hedef kitle filtresi hatası: %s", e, exc_info=True)
            users = []
        for u in users:
            Notification.objects.create(user=u, message=message[:250], url='/kurs/derslerim/')
        messages.success(request, f'Toplu duyuru {len(users)} öğrenciye gönderildi.')
        return redirect('teacher_panel')
    return render(request, 'courses/bulk_announcement.html', {
        'course': None, 'all_departments': all_departments, 'all_grades': all_grades,
    })


@login_required
def join_by_code(request):
    if request.method == 'POST':
        code = request.POST.get('code', '').upper().strip()
        try:
            course = Course.objects.get(code=code)
        except Course.DoesNotExist:
            messages.error(request, 'Kod geçersiz.')
            return redirect('my_courses')
        
        enroll, created = Enrollment.objects.get_or_create(user=request.user, course=course)
        
        if created:
            if request.user.role == User.Roles.GUEST_STUDENT:
                enroll.status = Enrollment.Status.PENDING
                enroll.save()
                Notification.objects.create(
                    user=course.teacher, 
                    message=f"{request.user.get_full_name()} dersi için katılım isteği gönderdi: {course.name}", 
                    url=f'/kurs/akademisyen/panel/#enrollment-requests'
                )
                messages.info(request, 'Katılım isteğiniz hocaya iletildi.')
            elif request.user.role == User.Roles.STUDENT:
                try:
                    profile = request.user.profile
                    if course.student_eligible(request.user):
                        enroll.status = Enrollment.Status.APPROVED
                        enroll.save()
                        messages.success(request, 'Derse eklendiniz.')
                    else:
                        enroll.status = Enrollment.Status.PENDING
                        enroll.save()
                        Notification.objects.create(
                            user=course.teacher, 
                            message=f"{request.user.get_full_name()} dersi için katılım isteği gönderdi: {course.name} (Bölüm: {profile.department}, Sınıf: {profile.grade})", 
                            url=f'/kurs/akademisyen/panel/#enrollment-requests'
                        )
                        messages.info(request, 'Katılım isteğiniz hocaya iletildi. Onay bekleniyor.')
                except StudentProfile.DoesNotExist:
                    enroll.status = Enrollment.Status.PENDING
                    enroll.save()
                    Notification.objects.create(
                        user=course.teacher, 
                        message=f"{request.user.get_full_name()} dersi için katılım isteği gönderdi: {course.name}", 
                        url=f'/kurs/akademisyen/panel/#enrollment-requests'
                    )
                    messages.info(request, 'Katılım isteğiniz hocaya iletildi. Profil bilgilerinizi tamamlamanız gerekiyor.')
            else:
                enroll.status = Enrollment.Status.PENDING
                enroll.save()
                Notification.objects.create(
                    user=course.teacher, 
                    message=f"{request.user.get_full_name()} dersi için katılım isteği gönderdi: {course.name}", 
                    url=f'/kurs/akademisyen/panel/#enrollment-requests'
                )
                messages.info(request, 'Katılım isteğiniz hocaya iletildi.')
        else:
            if enroll.status == Enrollment.Status.APPROVED:
                messages.info(request, 'Bu derse zaten kayıtlısınız.')
            elif enroll.status == Enrollment.Status.PENDING:
                messages.info(request, 'Kayıt talebiniz bekliyor.')
            else:
                enroll.status = Enrollment.Status.PENDING
                enroll.save()
                Notification.objects.create(
                    user=course.teacher, 
                    message=f"{request.user.get_full_name()} dersi için tekrar katılım isteği gönderdi: {course.name}", 
                    url=f'/kurs/akademisyen/panel/#enrollment-requests'
                )
                messages.info(request, 'Kayıt talebiniz tekrar gönderildi.')
    
    return redirect('my_courses')


@login_required
def course_detail(request, course_id):
    from courses.templatetags.date_filters import is_course_time_passed, is_course_start_time_reached

    course = get_object_or_404(Course, id=course_id)
    
    if request.user.is_authenticated:
        Notification.objects.filter(
            user=request.user,
            url=f'/kurs/ders-detay/{course_id}/',
            is_read=False
        ).update(is_read=True)
        Notification.objects.filter(
            user=request.user,
            message__icontains=course.code,
            is_read=False
        ).update(is_read=True)
    
    restrictions = []
    depts = course.target_departments if isinstance(course.target_departments, list) and course.target_departments else [course.allowed_department]
    grades = course.target_grades if isinstance(course.target_grades, list) and course.target_grades else [course.allowed_grade]
    if len(depts) > 1 or len(grades) > 1:
        restrictions.append(f"Bölümler: {', '.join(str(d) for d in depts)}")
        restrictions.append(f"Sınıflar: {', '.join(f'{g}. Sınıf' for g in grades)}")
    else:
        faculty_display = dict(Course.Faculty.choices).get(course.allowed_faculty, course.allowed_faculty)
        restrictions.append(f"Fakülte: {faculty_display}")
        restrictions.append(f"Bölüm: {course.allowed_department}")
        restrictions.append(f"Sınıf: {course.allowed_grade}. Sınıf")
    
    materials = []
    recordings = []
    announcements = []
    can_view_materials = False

    if request.user.is_authenticated:
        if request.user.role == User.Roles.TEACHER and course.is_teacher(request.user):
            # Zamanı geçen dersin katılım taleplerini otomatik sil (akademisyen görmez)
            if is_course_time_passed(course):
                Enrollment.objects.filter(course=course, status=Enrollment.Status.PENDING).delete()
            materials = CourseMaterial.objects.filter(course=course).order_by('-uploaded_at')
            from courses.models import CourseRecording
            recordings = CourseRecording.objects.filter(course=course).order_by('-uploaded_at')
            announcements = CourseAnnouncement.objects.filter(course=course).select_related('created_by').order_by('-created_at')[:10]
            can_view_materials = True
        elif request.user.role in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
            enrollment = Enrollment.objects.filter(
                user=request.user,
                course=course,
                status=Enrollment.Status.APPROVED
            ).exists()
            if enrollment:
                materials = CourseMaterial.objects.filter(course=course).order_by('-uploaded_at')
                from courses.models import CourseRecording
                recordings = CourseRecording.objects.filter(course=course).order_by('-uploaded_at')
                announcements = CourseAnnouncement.objects.filter(course=course).select_related('created_by').order_by('-created_at')[:10]
                can_view_materials = True

    total_enrolled_students = Enrollment.objects.filter(course=course, status=Enrollment.Status.APPROVED).count()
    pending_students_count = Enrollment.objects.filter(course=course, status=Enrollment.Status.PENDING).count()
    context = {
        'course': course,
        'restrictions': restrictions,
        'materials': materials,
        'recordings': recordings,
        'announcements': announcements,
        'can_view_materials': can_view_materials,
        'course_time_passed': is_course_time_passed(course),
        'course_start_time_reached': is_course_start_time_reached(course),
        'total_enrolled_students': total_enrolled_students,
        'pending_students_count': pending_students_count,
    }
    return render(request, 'courses/course_detail.html', context)


@login_required
def course_detail_by_code(request, code):
    try:
        course = Course.objects.get(code=code.upper())
        return course_detail(request, course.id)
    except Course.DoesNotExist:
        raise Http404("Ders bulunamadı")


@login_required
def approve_enrollment(request, enrollment_id, decision):
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    try:
        enroll = Enrollment.objects.select_related('course', 'user').get(id=enrollment_id, course__teacher=request.user)
    except Enrollment.DoesNotExist:
        messages.error(request, 'Kayıt bulunamadı.')
        return redirect('teacher_panel')
    if decision == 'approve':
        enroll.status = Enrollment.Status.APPROVED
        enroll.save()
        Notification.objects.create(
            user=enroll.user, 
            message=f"{enroll.course.name} dersine kabul edildiniz. Ders kodunu kullanarak derse katılabilirsiniz.", 
            url=f'/kurs/ders-detay/{enroll.course.id}/'
        )
    else:
        enroll.status = Enrollment.Status.REJECTED
        enroll.save()
        Notification.objects.create(
            user=enroll.user, 
            message=f"{enroll.course.name} dersi isteğiniz reddedildi", 
            url=''
        )
    return redirect('teacher_panel')


@login_required
def bulk_approve_enrollments(request):
    """Seçilen katılım taleplerini toplu kabul veya toplu reddet."""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    if request.method != 'POST':
        return redirect('teacher_panel')
    action = request.POST.get('action')  # 'approve' | 'reject'
    ids = request.POST.getlist('enrollment_ids')
    if not action or action not in ('approve', 'reject') or not ids:
        messages.warning(request, 'Lütfen en az bir talep seçin ve işlem türünü belirleyin.')
        return redirect('teacher_panel')
    try:
        id_list = [int(x) for x in ids if str(x).isdigit()]
    except (ValueError, TypeError):
        id_list = []
    if not id_list:
        messages.warning(request, 'Geçerli talep seçilmedi.')
        return redirect('teacher_panel')
    # Sadece bu akademisyenin derslerine ait ve bekleyen talepleri al
    qs = Enrollment.objects.filter(
        id__in=id_list,
        course__teacher=request.user,
        status=Enrollment.Status.PENDING
    ).select_related('course', 'user')
    updated = 0
    for enroll in qs:
        if action == 'approve':
            enroll.status = Enrollment.Status.APPROVED
            enroll.save()
            Notification.objects.create(
                user=enroll.user,
                message=f"{enroll.course.name} dersine kabul edildiniz. Ders kodunu kullanarak derse katılabilirsiniz.",
                url=f'/kurs/ders-detay/{enroll.course.id}/'
            )
        else:
            enroll.status = Enrollment.Status.REJECTED
            enroll.save()
            Notification.objects.create(
                user=enroll.user,
                message=f"{enroll.course.name} dersi isteğiniz reddedildi",
                url=''
            )
        updated += 1
    if action == 'approve':
        messages.success(request, f'{updated} katılım talebi kabul edildi.')
    else:
        messages.success(request, f'{updated} katılım talebi reddedildi.')
    return redirect(reverse('teacher_panel') + '#enrollment-requests')


@login_required
def course_enrolled_list(request, course_id):
    """Derse kayıtlı kişileri listele (akademisyen). Ana veya ek akademisyen erişebilir."""
    course = get_object_or_404(Course, id=course_id)
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        messages.error(request, 'Bu sayfaya erişim yetkiniz yok.')
        return redirect('teacher_panel')
    enrollments_qs = Enrollment.objects.filter(course=course).select_related('user').order_by(
        'status', 'user__first_name', 'user__last_name'
    )
    search_q = (request.GET.get('q') or '').strip()[:100]
    if search_q:
        enrollments_qs = enrollments_qs.filter(
            Q(user__first_name__icontains=search_q) | Q(user__last_name__icontains=search_q) |
            Q(user__email__icontains=search_q)
        )
    co_teachers = list(course.co_teachers.select_related('user').order_by('added_at'))
    from django.core.paginator import Paginator
    per_page = getattr(settings, 'PAGINATION_ATTENDANCE_PER_PAGE', 50)
    paginator = Paginator(enrollments_qs, per_page)
    page_num = _safe_int(request.GET.get('page'), 1)
    enrollments_page = paginator.get_page(page_num)
    page_start = (enrollments_page.number - 1) * per_page + 1 if enrollments_page else 0
    return render(request, 'courses/course_enrolled_list.html', {
        'course': course,
        'enrollments_page': enrollments_page,
        'page_start': page_start,
        'co_teachers': co_teachers,
        'search_q': search_q,
    })


@login_required
def course_search_users(request, course_id):
    """Derse eklenecek kişi ara (akademisyen veya öğrenci). Eşleşen tüm kayıtlı kullanıcıları döner."""
    try:
        course = get_object_or_404(Course, id=course_id)
        if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
            return JsonResponse({'error': 'Yetkiniz yok'}, status=403)
        q = (request.GET.get('q') or '').strip()[:100]
        if not q:
            return JsonResponse({'users': []})
        already_user_ids = set(
            Enrollment.objects.filter(course=course).values_list('user_id', flat=True)
        )
        already_user_ids.add(course.teacher_id)
        already_user_ids.update(course.co_teachers.values_list('user_id', flat=True))
        qs = User.objects.filter(
            Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q)
        ).exclude(id__in=already_user_ids).filter(
            role__in=[User.Roles.TEACHER, User.Roles.STUDENT, User.Roles.GUEST_STUDENT]
        ).order_by('first_name', 'last_name', 'email')[:50]
        users = [
            {
                'id': u.id,
                'name': u.get_full_name() or u.email or str(u.id),
                'email': u.email or '',
                'role': u.role,
                'role_display': u.get_role_display(),
            }
            for u in qs
        ]
        return JsonResponse({'users': users})
    except Exception as e:
        logger.exception("course_search_users hatası: %s", e)
        return JsonResponse({'error': 'Arama sırasında hata oluştu.', 'users': []}, status=500)


@login_required
def course_add_person(request, course_id):
    """Derse akademisyen veya öğrenci ekle. POST: user_id, add_as (teacher|student)."""
    course = get_object_or_404(Course, id=course_id)
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('teacher_panel')
    if request.method != 'POST':
        return redirect('course_enrolled_list', course_id=course.id)
    user_id = request.POST.get('user_id')
    add_as = (request.POST.get('add_as') or '').strip().lower()
    if not user_id or add_as not in ('teacher', 'student'):
        messages.error(request, 'Geçersiz istek.')
        return redirect('course_enrolled_list', course_id=course.id)
    try:
        target_user = User.objects.get(id=int(user_id))
    except (ValueError, User.DoesNotExist):
        messages.error(request, 'Kullanıcı bulunamadı.')
        return redirect('course_enrolled_list', course_id=course.id)
    if add_as == 'teacher':
        if target_user.role != User.Roles.TEACHER:
            messages.error(request, 'Sadece akademisyen rolündeki kullanıcılar derse akademisyen olarak eklenebilir.')
            return redirect('course_enrolled_list', course_id=course.id)
        if target_user.id == course.teacher_id:
            messages.info(request, 'Bu kullanıcı zaten dersin ana akademisyeni.')
            return redirect('course_enrolled_list', course_id=course.id)
        _, created = CourseCoTeacher.objects.get_or_create(course=course, user=target_user)
        if created:
            Notification.objects.create(
                user=target_user,
                message=f'"{course.name}" dersine ek akademisyen olarak eklendiniz.',
                url=reverse('course_detail', args=[course.id]),
            )
            messages.success(request, f'{target_user.get_full_name() or target_user.email} derse akademisyen olarak eklendi.')
        else:
            messages.info(request, 'Bu kişi zaten derse ek akademisyen olarak kayıtlı.')
    else:
        if target_user.role not in (User.Roles.STUDENT, User.Roles.GUEST_STUDENT):
            messages.error(request, 'Sadece öğrenci rolündeki kullanıcılar derse öğrenci olarak eklenebilir.')
            return redirect('course_enrolled_list', course_id=course.id)
        _, created = Enrollment.objects.get_or_create(
            course=course, user=target_user,
            defaults={'status': Enrollment.Status.APPROVED}
        )
        if created:
            Notification.objects.create(
                user=target_user,
                message=f'"{course.name}" dersine kaydınız yapıldı. Ders kodunu kullanarak derse erişebilirsiniz.',
                url=reverse('course_detail', args=[course.id]),
            )
            messages.success(request, f'{target_user.get_full_name() or target_user.email} derse öğrenci olarak eklendi.')
        else:
            enr = Enrollment.objects.get(course=course, user=target_user)
            if enr.status != Enrollment.Status.APPROVED:
                enr.status = Enrollment.Status.APPROVED
                enr.save(update_fields=['status'])
                Notification.objects.create(
                    user=target_user,
                    message=f'"{course.name}" dersine kaydınız onaylandı.',
                    url=reverse('course_detail', args=[course.id]),
                )
                messages.success(request, 'Kayıt onaylandı ve bildirim gönderildi.')
            else:
                messages.info(request, 'Bu kişi zaten derse kayıtlı.')
    return redirect('course_enrolled_list', course_id=course.id)


@login_required
def course_remove_person(request, course_id):
    """Derse kayıtlı bir öğrenciyi veya ek akademisyeni dersten kaldır."""
    course = get_object_or_404(Course, id=course_id)
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('teacher_panel')
    if request.method != 'POST':
        return redirect('course_enrolled_list', course_id=course.id)
    user_id = request.POST.get('user_id')
    remove_type = (request.POST.get('remove_type') or '').strip().lower()
    if not user_id or remove_type not in ('student', 'teacher'):
        messages.error(request, 'Geçersiz istek.')
        return redirect('course_enrolled_list', course_id=course.id)
    try:
        target_user = User.objects.get(id=int(user_id))
    except (ValueError, User.DoesNotExist):
        messages.error(request, 'Kullanıcı bulunamadı.')
        return redirect('course_enrolled_list', course_id=course.id)
    if remove_type == 'teacher':
        if target_user.id == course.teacher_id:
            messages.error(request, 'Dersin ana akademisyeni dersten kaldırılamaz.')
            return redirect('course_enrolled_list', course_id=course.id)
        deleted = CourseCoTeacher.objects.filter(course=course, user=target_user).delete()
        if deleted[0]:
            Notification.objects.create(
                user=target_user,
                message=f'"{course.name}" dersinden ek akademisyen olarak çıkarıldınız.',
                url=reverse('my_courses'),
            )
            messages.success(request, f'{target_user.get_full_name() or target_user.email} dersten kaldırıldı.')
        else:
            messages.info(request, 'Bu kişi zaten derste ek akademisyen değil.')
    else:
        enr = Enrollment.objects.filter(course=course, user=target_user).first()
        if enr:
            enr.delete()
            Notification.objects.create(
                user=target_user,
                message=f'"{course.name}" dersinden kaydınız kaldırıldı.',
                url=reverse('my_courses'),
            )
            messages.success(request, f'{target_user.get_full_name() or target_user.email} dersten kaldırıldı.')
        else:
            messages.info(request, 'Bu kişi derse kayıtlı değil.')
    return redirect('course_enrolled_list', course_id=course.id)


@login_required
def course_attendance(request, course_id):
    from courses.templatetags.date_filters import is_course_time_passed

    course = get_object_or_404(Course, id=course_id)
    
    is_teacher = request.user.role == User.Roles.TEACHER and course.is_teacher(request.user)
    
    is_student = request.user.role in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]
    can_student_view = False
    
    if is_student:
        enrollment = Enrollment.objects.filter(
            user=request.user,
            course=course,
            status=Enrollment.Status.APPROVED
        ).exists()
        
        if enrollment:
            if is_course_time_passed(course) or course.is_finished:
                can_student_view = True
    
    if not is_teacher and not can_student_view:
        messages.error(request, 'Bu sayfaya erişim yetkiniz yok.')
        return redirect('my_courses')
    
    enrollments_qs = Enrollment.objects.filter(
        course=course,
        status=Enrollment.Status.APPROVED
    ).select_related('user').order_by('user__first_name', 'user__last_name')

    # Yoklama sayfasında öğrenci listesini sayfala (binlerce öğrencide performans)
    from django.core.paginator import Paginator
    per_page = getattr(settings, 'PAGINATION_ATTENDANCE_PER_PAGE', 50)
    paginator = Paginator(enrollments_qs, per_page)
    page_num = _safe_int(request.GET.get('page'), 1)
    enrollments_page = paginator.get_page(page_num)
    enrollments = enrollments_page.object_list

    attendance_dates = Attendance.objects.filter(
        course=course
    ).values_list('date', flat=True).distinct().order_by('-date')
    attendance_dates_list = list(attendance_dates)

    # Sadece bu sayfadaki öğrencilerin yoklamalarını al (binlerce öğrencide bellek tasarrufu)
    student_ids_page = [e.user_id for e in enrollments]
    all_attendances = Attendance.objects.filter(
        course=course, student_id__in=student_ids_page
    ).values_list('student_id', 'date', 'status')
    attendance_by_student_date = {(s, d): st for s, d, st in all_attendances}
    student_stats_cache = {}
    for sid, _, status in all_attendances:
        if sid not in student_stats_cache:
            student_stats_cache[sid] = {'total': 0, 'present': 0, 'absent': 0}
        student_stats_cache[sid]['total'] += 1
        if status == Attendance.Status.PRESENT:
            student_stats_cache[sid]['present'] += 1
        elif status == Attendance.Status.ABSENT:
            student_stats_cache[sid]['absent'] += 1

    students_attendance = []
    for enrollment in enrollments:
        student = enrollment.user
        status_list = [
            attendance_by_student_date.get((student.id, date))
            for date in attendance_dates_list
        ]
        stats = student_stats_cache.get(student.id, {'total': 0, 'present': 0, 'absent': 0})
        total_attendance = stats['total']
        present_count = stats['present']
        absent_count = stats['absent']
        attendance_percentage = (present_count / total_attendance * 100) if total_attendance > 0 else 0
        students_attendance.append({
            'student': student,
            'status_list': status_list,
            'total_attendance': total_attendance,
            'present_count': present_count,
            'absent_count': absent_count,
            'attendance_percentage': round(attendance_percentage, 1)
        })
    
    student_attendance = None
    student_stats = None
    if is_student and can_student_view:
        student_attendance = Attendance.objects.filter(
            course=course,
            student=request.user
        ).order_by('-date')
        
        total = student_attendance.count()
        present_count = student_attendance.filter(status=Attendance.Status.PRESENT).count()
        absent_count = student_attendance.filter(status=Attendance.Status.ABSENT).count()
        attendance_percentage = (present_count / total * 100) if total > 0 else 0
        
        student_stats = {
            'total': total,
            'present_count': present_count,
            'absent_count': absent_count,
            'attendance_percentage': round(attendance_percentage, 1)
        }
    
    context = {
        'course': course,
        'students_attendance': students_attendance,
        'attendance_dates': attendance_dates_list,
        'is_teacher': is_teacher,
        'is_student': is_student,
        'student_attendance': student_attendance,
        'student_stats': student_stats,
        'enrollments_page': enrollments_page,
    }
    
    return render(request, 'courses/course_attendance.html', context)


def _safe_filename_part(s, max_len=50):
    """Dosya adı için güvenli parça: sadece harf, rakam, boşluk, tire, alt çizgi. Uzunluk sınırlı."""
    if not s:
        return ''
    s = "".join(c if c.isalnum() or c in ' -_' else '_' for c in str(s).strip())
    return s[:max_len].strip(' _') or 'dosya'


def _csv_response(filename, rows, encoding='utf-8-sig'):
    """CSV dosyası döndürür (Excel uyumlu, Türkçe karakter için BOM)."""
    import csv
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=';', lineterminator='\r\n')
    writer.writerows(rows)
    response = HttpResponse(buffer.getvalue().encode(encoding), content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


def _docx_professional_table_response(filename, document_title, headers, rows, subtitle=''):
    """Word belgesi: okul logosu, üniversite/site adı, alt başlık (ders/ödev bilgisi), başlık ve tablo. Profesyonel rapor formatı."""
    try:
        from docx import Document
        from docx.shared import Pt, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH
    except ImportError:
        csv_rows = [[str(h) for h in headers]] + [[str(c) for c in row] for row in rows]
        return _csv_response(filename.replace('.docx', '.csv'), csv_rows)
    doc = Document()
    # Logo (static img/mtu-logo.png veya SiteSettings'ten)
    try:
        from django.contrib.staticfiles.finders import find
        logo_path = find('img/mtu-logo.png') or find('img/mtu-logo.svg')
        if logo_path and logo_path.lower().endswith('.png'):
            doc.add_picture(logo_path, width=Inches(1.25))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif logo_path and logo_path.lower().endswith('.svg'):
            # python-docx SVG desteklemez; PNG tercih edilir
            pass
    except Exception as e:
        logger.debug("Docx logo eklenemedi: %s", e)
    # Üniversite / site adı
    try:
        from ozal_online.models import SiteSettings
        s = SiteSettings.load()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(getattr(s, 'university_name', None) or getattr(s, 'site_name', None) or 'MTÜ Online Eğitim')
        run.bold = True
        run.font.size = Pt(14)
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.add_run(getattr(s, 'site_name', None) or 'Online Eğitim Platformu').font.size = Pt(11)
    except Exception as e:
        logger.debug("Docx SiteSettings kullanılamadı, varsayılan metin: %s", e)
        doc.add_paragraph('Malatya Turgut Özal Üniversitesi', style='Normal').alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.add_paragraph('Online Eğitim Platformu', style='Normal').alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph()  # boşluk
    if subtitle:
        p_sub = doc.add_paragraph(subtitle)
        p_sub.paragraph_format.space_after = Pt(6)
        for run in p_sub.runs:
            run.font.size = Pt(10)
            run.italic = True
    doc.add_heading(document_title, level=0)
    doc.paragraphs[-1].paragraph_format.space_after = Pt(12)
    # Tablo
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    hdr = table.rows[0].cells
    for i, text in enumerate(headers):
        hdr[i].text = str(text)
        for paragraph in hdr[i].paragraphs:
            for run in paragraph.runs:
                run.bold = True
            paragraph.paragraph_format.space_before = Pt(4)
            paragraph.paragraph_format.space_after = Pt(4)
    col_widths = [Inches(1.5)] * min(2, len(headers)) + [Inches(1.0)] * max(0, len(headers) - 2)
    for i, col in enumerate(table.columns):
        if i < len(col_widths):
            col.width = col_widths[i]
    for r_idx, row_data in enumerate(rows):
        row_cells = table.rows[r_idx + 1].cells
        for c_idx, cell_text in enumerate(row_data):
            if c_idx < len(row_cells):
                row_cells[c_idx].text = str(cell_text)[:500]
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    # Tarayıcının URL'deki "indir" yerine gerçek dosya adını kullanması için RFC 5987
    safe_name = filename.replace('"', '')
    response['Content-Disposition'] = f'attachment; filename="{safe_name}"; filename*=UTF-8\'\'{quote(safe_name)}'
    return response


def _docx_table_response(filename, title, headers, rows):
    """Word belgesi döndürür (profesyonel format: logo, kurum adı, başlık, tablo)."""
    return _docx_professional_table_response(filename, title, headers, rows, subtitle='')


@login_required
def course_attendance_download(request, course_id):
    """Akademisyen: Yoklama tablosunu CSV olarak indirir (tüm öğrenciler)."""
    course = get_object_or_404(Course, id=course_id)
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    enrollments = list(
        Enrollment.objects.filter(course=course, status=Enrollment.Status.APPROVED)
        .select_related('user').order_by('user__first_name', 'user__last_name')
    )
    attendance_dates_list = list(
        Attendance.objects.filter(course=course).values_list('date', flat=True).distinct().order_by('-date')
    )
    all_attendances = Attendance.objects.filter(
        course=course, student_id__in=[e.user_id for e in enrollments]
    ).values_list('student_id', 'date', 'status')
    attendance_by_student_date = {(s, d): st for s, d, st in all_attendances}
    student_stats_cache = {}
    for sid, _, status in all_attendances:
        if sid not in student_stats_cache:
            student_stats_cache[sid] = {'total': 0, 'present': 0, 'absent': 0}
        student_stats_cache[sid]['total'] += 1
        if status == Attendance.Status.PRESENT:
            student_stats_cache[sid]['present'] += 1
        elif status == Attendance.Status.ABSENT:
            student_stats_cache[sid]['absent'] += 1
    headers = ['Öğrenci Adı', 'E-posta'] + [d.strftime('%d.%m.%Y') for d in attendance_dates_list] + ['Geldi', 'Gelmedi', 'Katılım (%)']
    rows = []
    for enrollment in enrollments:
        student = enrollment.user
        status_list = [
            attendance_by_student_date.get((student.id, date))
            for date in attendance_dates_list
        ]
        stats = student_stats_cache.get(student.id, {'total': 0, 'present': 0, 'absent': 0})
        total_attendance = stats['total']
        present_count = stats['present']
        absent_count = stats['absent']
        attendance_percentage = (present_count / total_attendance * 100) if total_attendance > 0 else 0
        status_cells = []
        for st in status_list:
            if st == Attendance.Status.PRESENT:
                status_cells.append('Geldi')
            elif st == Attendance.Status.ABSENT:
                status_cells.append('Gelmedi')
            else:
                status_cells.append('-')
        row = [
            (student.get_full_name() or student.username or ''),
            student.email or '',
            *status_cells,
            str(present_count),
            str(absent_count),
            f'{round(attendance_percentage, 1)}%'
        ]
        rows.append(row)
    ders = _safe_filename_part(course.name, 55)
    return _docx_professional_table_response(
        f'Yoklama_{ders}.docx', f'Yoklama — {course.name}', headers, rows,
        subtitle=f'Ders: {course.name}'
    )


@login_required
def upload_material(request, course_id):
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    
    if request.method == 'POST':
        form = CourseMaterialForm(request.POST, request.FILES)
        if form.is_valid():
            material = form.save(commit=False)
            material.course = course
            material.uploaded_by = request.user
            material.save()
            messages.success(request, 'Materyal başarıyla yüklendi.')
            return redirect('course_materials', course_id=course_id)
    else:
        form = CourseMaterialForm()
    
    return render(request, 'courses/upload_material.html', {
        'form': form,
        'course': course
    })


@login_required
def edit_material(request, material_id):
    """Akademisyen: Materyal başlık, tür, açıklama ve isteğe bağlı dosya güncelleme."""
    material = get_object_or_404(CourseMaterial, id=material_id)
    course = material.course
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    if request.method == 'POST':
        form = CourseMaterialEditForm(request.POST, request.FILES, instance=material)
        if form.is_valid():
            form.save()
            messages.success(request, 'Materyal güncellendi.')
            return redirect('course_materials', course_id=course.id)
    else:
        form = CourseMaterialEditForm(instance=material)
    return render(request, 'courses/edit_material.html', {
        'form': form,
        'material': material,
        'course': course,
    })


@login_required
def course_materials(request, course_id):
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    from django.core.paginator import Paginator
    from django.db.models import Count
    from courses.models import CourseMaterialDownload
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    materials_qs = CourseMaterial.objects.filter(course=course).select_related('uploaded_by').annotate(
        download_count=Count('download_logs', distinct=True)
    ).order_by('-uploaded_at')
    per_page = getattr(settings, 'PAGINATION_MATERIALS_PER_PAGE', 20)
    paginator = Paginator(materials_qs, per_page)
    page_num = _safe_int(request.GET.get('page'), 1)
    materials_page = paginator.get_page(page_num)
    
    return render(request, 'courses/course_materials.html', {
        'course': course,
        'materials': materials_page.object_list,
        'materials_page': materials_page,
    })


@login_required
def material_download_logs(request, material_id):
    """Akademisyen: Bu materyali indiren öğrencilerin listesi."""
    from courses.models import CourseMaterial, CourseMaterialDownload
    material = get_object_or_404(CourseMaterial, id=material_id)
    course = material.course
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    logs = CourseMaterialDownload.objects.filter(material=material).select_related('user').order_by('-downloaded_at')
    return render(request, 'courses/material_download_logs.html', {
        'material': material,
        'course': course,
        'logs': logs,
    })


@login_required
def material_download_logs_download(request, material_id):
    """Akademisyen: Materyali indirenler listesini Word belgesi olarak indirir."""
    from courses.models import CourseMaterial, CourseMaterialDownload
    material = get_object_or_404(CourseMaterial, id=material_id)
    course = material.course
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    logs = CourseMaterialDownload.objects.filter(material=material).select_related('user').order_by('-downloaded_at')
    # Log ekranı formatı: tarih mutlaka dahil; Excel’de doğru ayrışması için sütun sırası sabit
    headers = ['#', 'Öğrenci Adı', 'E-posta', 'İndirme Tarihi', 'IP Adresi', 'Tarayıcı/Cihaz']
    rows = []
    for i, log in enumerate(logs, 1):
        rows.append([
            str(i),
            log.user.get_full_name() or log.user.username or '',
            log.user.email or '',
            log.downloaded_at.strftime('%d.%m.%Y %H:%M') if log.downloaded_at else '',
            log.ip_address or '',
            (log.user_agent or '')[:400],
        ])
    ders = _safe_filename_part(course.name, 30)
    materyal = _safe_filename_part(material.title, 40)
    return _docx_professional_table_response(
        f'Materyal_Indirenler_{ders}_{materyal}.docx',
        f'Materyal İndirenler — {material.title}',
        headers,
        rows,
        subtitle=f'Ders: {course.name} — Materyal: {material.title}',
    )


# ---------- Ders kaydı (recording) ----------

@login_required
def recording_list(request, course_id):
    """Ders kayıtları listesi (akademisyen; ana veya ek akademisyen)."""
    from courses.models import CourseRecording
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    course = get_object_or_404(Course, id=course_id)
    if not course.is_teacher(request.user):
        messages.error(request, 'Bu sayfaya erişim yetkiniz yok.')
        return redirect('course_detail', course_id=course.id)
    recordings = CourseRecording.objects.filter(course=course).select_related('uploaded_by').order_by('-uploaded_at')
    return render(request, 'courses/recording_list.html', {
        'course': course,
        'recordings': recordings,
    })


@login_required
def recording_upload(request, course_id):
    """Akademisyen: Ders kaydı (video) yükle (ana veya ek akademisyen)."""
    from courses.models import CourseRecording
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    course = get_object_or_404(Course, id=course_id)
    if not course.is_teacher(request.user):
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('course_detail', course_id=course.id)
    if request.method == 'POST':
        title = (request.POST.get('title') or '').strip()
        description = (request.POST.get('description') or '').strip()
        f = request.FILES.get('file')
        if title and f:
            rec = CourseRecording(course=course, title=title, description=description, file=f, uploaded_by=request.user)
            rec.save()
            messages.success(request, 'Ders kaydı yüklendi. Öğrenciler ders kayıtları sayfasından izleyebilir.')
            return redirect('recording_list', course_id=course_id)
        messages.error(request, 'Başlık ve video dosyası gerekli.')
    return render(request, 'courses/recording_upload.html', {'course': course})


@login_required
def view_recording(request, recording_id):
    """Kayıt izleme sayfası (video oynatıcı). Öğrenci açtığında izleme kaydı düşer."""
    from courses.models import CourseRecording, CourseRecordingView
    recording = get_object_or_404(CourseRecording, id=recording_id)
    course = recording.course
    is_teacher = request.user.role == User.Roles.TEACHER and course.is_teacher(request.user)
    if not is_teacher:
        enrollment = Enrollment.objects.filter(
            user=request.user,
            course=course,
            status=Enrollment.Status.APPROVED
        ).exists()
        if not enrollment or request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
            return HttpResponseForbidden('Bu kaydı izleme yetkiniz yok.')
        CourseRecordingView.objects.create(recording=recording, user=request.user)
    view_logs = CourseRecordingView.objects.filter(recording=recording).select_related('user').order_by('-viewed_at') if is_teacher else None
    return render(request, 'courses/view_recording.html', {
        'recording': recording,
        'course': course,
        'is_teacher': is_teacher,
        'view_logs': view_logs,
    })


@login_required
def recording_view_logs(request, recording_id):
    """Akademisyen: Bu kaydı izleyen öğrencilerin listesi."""
    from courses.models import CourseRecording, CourseRecordingView
    recording = get_object_or_404(CourseRecording, id=recording_id)
    course = recording.course
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    logs = CourseRecordingView.objects.filter(recording=recording).select_related('user').order_by('-viewed_at')
    return render(request, 'courses/recording_view_logs.html', {
        'recording': recording,
        'course': course,
        'logs': logs,
    })


@login_required
def recording_view_logs_download(request, recording_id):
    """Akademisyen: Kaydı izleyenler listesini Word belgesi olarak indirir."""
    from courses.models import CourseRecording, CourseRecordingView
    recording = get_object_or_404(CourseRecording, id=recording_id)
    course = recording.course
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    logs = CourseRecordingView.objects.filter(recording=recording).select_related('user').order_by('-viewed_at')
    headers = ['#', 'Öğrenci Adı', 'E-posta', 'İzleme Tarihi']
    rows = []
    for i, log in enumerate(logs, 1):
        rows.append([
            str(i),
            log.user.get_full_name() or log.user.username or '',
            log.user.email or '',
            log.viewed_at.strftime('%d.%m.%Y %H:%M'),
        ])
    ders = _safe_filename_part(course.name, 30)
    kayit = _safe_filename_part(recording.title, 40)
    return _docx_professional_table_response(
        f'Ders_Kaydi_Izleyenler_{ders}_{kayit}.docx',
        f'Kayıt İzleyenler — {recording.title}',
        headers,
        rows,
        subtitle=f'Ders: {course.name} — Kayıt: {recording.title}',
    )


@login_required
def recording_serve(request, recording_id):
    """Ders kaydı video dosyasını sunar (izleme sayfasındaki video src)."""
    from courses.models import CourseRecording
    recording = get_object_or_404(CourseRecording, id=recording_id)
    course = recording.course
    if request.user.role == User.Roles.TEACHER and course.is_teacher(request.user):
        return serve_file(recording.file)
    if request.user.role in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        if Enrollment.objects.filter(user=request.user, course=course, status=Enrollment.Status.APPROVED).exists():
            return serve_file(recording.file)
    return HttpResponseForbidden('Erişim yetkiniz yok.')


def _can_view_material(request, material):
    """Materyali görüntüleme yetkisi var mı."""
    course = material.course
    if request.user.role == User.Roles.TEACHER and course.is_teacher(request.user):
        return True
    if request.user.role in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        return Enrollment.objects.filter(
            user=request.user, course=course, status=Enrollment.Status.APPROVED
        ).exists()
    return False


@login_required
def view_material_page(request, material_id):
    """Materyali yeni sekmede bir HTML sayfası içinde (iframe) gösterir; böylece PDF/dosya görünür."""
    material = get_object_or_404(CourseMaterial, id=material_id)
    if not _can_view_material(request, material):
        return HttpResponseForbidden('Bu materyale erişim yetkiniz yok.')
    return render(request, 'courses/view_material_page.html', {
        'material': material,
        'course': material.course,
    })


@login_required
def view_material(request, material_id):
    """Materyal dosyasını sunar (inline). view_material_page sayfasındaki iframe bu URL'yi kullanır."""
    material = get_object_or_404(CourseMaterial, id=material_id)
    course = material.course

    if request.user.role == User.Roles.TEACHER and course.is_teacher(request.user):
        return serve_file(material.file, force_download=(request.GET.get('download') == '1'))

    if request.user.role in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        enrollment = Enrollment.objects.filter(
            user=request.user,
            course=course,
            status=Enrollment.Status.APPROVED
        ).exists()
        if not enrollment:
            return HttpResponseForbidden('Bu derse kayıtlı değilsiniz.')
        # İndirme kaydı (akademisyen indirenleri görebilsin; log için IP ve user-agent)
        from courses.models import CourseMaterialDownload
        ip = (request.META.get('HTTP_X_FORWARDED_FOR') or request.META.get('REMOTE_ADDR') or '').split(',')[0].strip()[:45]
        user_agent = (request.META.get('HTTP_USER_AGENT') or '')[:500]
        CourseMaterialDownload.objects.create(
            material=material, user=request.user,
            ip_address=ip, user_agent=user_agent
        )
        return serve_file(material.file, force_download=(request.GET.get('download') == '1'))

    return HttpResponseForbidden('Erişim yetkiniz yok.')


def serve_file(file_field, force_download=None):
    """
    Materyal/teslim dosyasını sunar.
    - force_download=True: her zaman indirme (attachment).
    - force_download=False: her zaman tarayıcıda aç (inline).
    - force_download=None: Word (.doc/.docx) hariç inline; Word indirilir (tarayıcıda açılmaz).
    """
    name = file_field.name
    if not name:
        raise Http404("Dosya adı yok.")

    content = None
    try:
        with file_field.storage.open(name, 'rb') as f:
            content = f.read()
    except Exception as e:
        logger.debug("Materyal storage.open hatası (disk fallback deneniyor): %s", e)
        # DB'de yoksa eski materyaller diskte olabilir
        try:
            full_path = safe_join(str(settings.MEDIA_ROOT), name)
        except Exception:
            raise Http404("Dosya bulunamadı.")
        if os.path.exists(full_path) and os.path.isfile(full_path):
            with open(full_path, 'rb') as f:
                content = f.read()
            # Eski materyali DB'ye taşı (bir sonraki istekte 404 olmasın)
            try:
                from ozal_online.db_media_storage import DatabaseMediaStorage
                if isinstance(file_field.storage, DatabaseMediaStorage):
                    storage = DatabaseMediaStorage()
                    storage.save(name, ContentFile(content))
            except Exception as sync_err:
                logger.warning("Materyal DB'ye senkronize edilemedi: %s", sync_err)
        else:
            raise Http404("Dosya bulunamadı.")

    file_name = os.path.basename(name)
    lower = file_name.lower()
    if lower.endswith('.pdf'):
        content_type = 'application/pdf'
    elif lower.endswith(('.mp4', '.avi', '.mov', '.mkv', '.webm')):
        content_type = 'video/mp4'
    elif lower.endswith(('.ppt', '.pptx')):
        content_type = 'application/vnd.openxmlformats-officedocument.presentationml.presentation' if lower.endswith('.pptx') else 'application/vnd.ms-powerpoint'
    elif lower.endswith(('.doc', '.docx')):
        content_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' if lower.endswith('.docx') else 'application/msword'
    elif lower.endswith(('.jpg', '.jpeg')):
        content_type = 'image/jpeg'
    elif lower.endswith('.png'):
        content_type = 'image/png'
    elif lower.endswith('.gif'):
        content_type = 'image/gif'
    elif lower.endswith('.webp'):
        content_type = 'image/webp'
    else:
        content_type = 'application/octet-stream'

    # Word dosyaları hariç tarayıcıda aç (inline); Word veya ?download=1 ise indir
    is_word = lower.endswith(('.doc', '.docx'))
    if force_download is True or (force_download is None and is_word):
        disposition = 'attachment'
    else:
        disposition = 'inline'
    response = FileResponse(io.BytesIO(content), content_type=content_type)
    response['Content-Disposition'] = f'{disposition}; filename="{file_name}"'
    return response


@login_required
def delete_material(request, material_id):
    material = get_object_or_404(CourseMaterial, id=material_id)
    course = material.course
    
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('my_courses')
    
    if request.method == 'POST':
        material.file.delete(save=False)
        material.delete()
        messages.success(request, 'Materyal silindi.')
        return redirect('course_materials', course_id=course.id)
    
    return render(request, 'courses/delete_material.html', {
        'material': material,
        'course': course
    })


@login_required
def mark_notification_read(request, notification_id):
    from django.http import JsonResponse
    from courses.models import Notification
    from django.template.loader import render_to_string
    
    try:
        notification = Notification.objects.get(id=notification_id, user=request.user)
        notification.is_read = True
        notification.save()
        
        notifications = request.user.notifications.order_by('-created_at')[:10]
        unread_count = request.user.notifications.filter(is_read=False).count()
        
        notifications_html = render_to_string('partials/notification_list.html', {
            'recent_notifications': notifications
        }, request=request)
        
        return JsonResponse({
            'success': True,
            'unread_count': unread_count,
            'notifications_html': notifications_html
        })
    except Notification.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Bildirim bulunamadı'}, status=404)


@login_required
def delete_notification(request, notification_id):
    from django.http import JsonResponse
    from courses.models import Notification
    from django.template.loader import render_to_string
    
    try:
        notification = Notification.objects.get(id=notification_id, user=request.user)
        notification.delete()
        
        notifications = request.user.notifications.order_by('-created_at')[:10]
        unread_count = request.user.notifications.filter(is_read=False).count()
        
        notifications_html = render_to_string('partials/notification_list.html', {
            'recent_notifications': notifications
        }, request=request)
        
        return JsonResponse({
            'success': True,
            'unread_count': unread_count,
            'notifications_html': notifications_html
        })
    except Notification.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Bildirim bulunamadı'}, status=404)


@login_required
def get_notifications(request):
    from django.http import JsonResponse
    from courses.models import Notification
    from django.template.loader import render_to_string
    
    notifications = request.user.notifications.order_by('-created_at')[:10]
    unread_count = request.user.notifications.filter(is_read=False).count()
    
    notifications_html = render_to_string('partials/notification_list.html', {
        'recent_notifications': notifications
    }, request=request)
    
    return JsonResponse({
        'success': True,
        'unread_count': unread_count,
        'notifications_html': notifications_html
    })


@login_required
def mark_all_notifications_read(request):
    """Tüm bildirimleri okundu işaretle (sadece giriş yapan kullanıcının)."""
    from django.http import JsonResponse
    from courses.models import Notification
    from django.template.loader import render_to_string

    request.user.notifications.filter(is_read=False).update(is_read=True)
    notifications = request.user.notifications.order_by('-created_at')[:10]
    unread_count = 0
    notifications_html = render_to_string('partials/notification_list.html', {
        'recent_notifications': notifications
    }, request=request)
    return JsonResponse({
        'success': True,
        'unread_count': unread_count,
        'notifications_html': notifications_html
    })


@login_required
def delete_all_notifications(request):
    """Tüm bildirimleri sil (sadece giriş yapan kullanıcının)."""
    from django.http import JsonResponse
    from courses.models import Notification
    from django.template.loader import render_to_string

    request.user.notifications.all().delete()
    notifications = []
    unread_count = 0
    notifications_html = render_to_string('partials/notification_list.html', {
        'recent_notifications': notifications
    }, request=request)
    return JsonResponse({
        'success': True,
        'unread_count': unread_count,
        'notifications_html': notifications_html
    })


@login_required
def request_enrollment(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        messages.error(request, 'Sadece öğrenciler ders kaydı yapabilir.')
        return redirect('my_courses')
    
    existing = Enrollment.objects.filter(user=request.user, course=course).first()
    enrollment_created = False
    
    if existing:
        if existing.status == Enrollment.Status.APPROVED:
            messages.info(request, 'Bu derse zaten kayıtlısınız.')
        elif existing.status == Enrollment.Status.PENDING:
            messages.info(request, 'Kayıt talebiniz bekliyor.')
        else:
            existing.status = Enrollment.Status.PENDING
            existing.save()
            enrollment_created = True
            messages.success(request, 'Kayıt talebiniz gönderildi.')
    else:
        Enrollment.objects.create(user=request.user, course=course, status=Enrollment.Status.PENDING)
        enrollment_created = True
        messages.success(request, 'Kayıt talebiniz gönderildi.')
    
    if enrollment_created:
        Notification.objects.create(
            user=course.teacher,
            message=f"{request.user.get_full_name() or request.user.email} dersinize katılım talebi gönderdi: {course.name}",
            url=f"/kurs/akademisyen/panel/#enrollment-requests"
        )
    
    return redirect('course_detail', course_id=course.id)


@login_required
def join_meet_and_mark_attendance(request, course_id):
    from courses.templatetags.date_filters import is_course_time_passed, is_course_start_time_reached
    import re

    course = get_object_or_404(Course, id=course_id)

    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        messages.error(request, 'Sadece öğrenciler derse katılabilir.')
        return redirect('my_courses')

    if is_course_time_passed(course):
        messages.error(request, 'Zamanı geçen derslere katılınamaz.')
        return redirect('course_detail', course_id=course.id)

    if not is_course_start_time_reached(course):
        messages.error(request, 'Ders saati gelmeden derse katılınamaz.')
        return redirect('course_detail', course_id=course.id)
    
    enrollment = Enrollment.objects.filter(
        user=request.user,
        course=course,
        status=Enrollment.Status.APPROVED
    ).exists()
    
    if not enrollment:
        messages.error(request, 'Bu derse kayıtlı değilsiniz.')
        return redirect('my_courses')
    
    if course.course_date:
        Attendance.objects.update_or_create(
            course=course,
            student=request.user,
            date=course.course_date,
            defaults={'status': Attendance.Status.PRESENT}
        )
    
    # Placeholder (sahte) Meet linklerini engelle
    if course.meet_link and not course.google_event_id:
        m = re.match(r"^https?://meet\.google\.com/[a-z]{3}-[a-z]{4}-[a-z]{3}/?$", course.meet_link.strip())
        if m:
            messages.error(
                request,
                "Ders linki geçersiz (placeholder Google Meet linki). Akademisyen Google OAuth bağlantısını tamamlayıp dersi tekrar başlatmalıdır."
            )
            return redirect('course_detail', course_id=course.id)

    if course.meet_link:
        return redirect(course.meet_link)
    else:
        messages.error(request, 'Ders linki bulunamadı.')
        return redirect('course_detail', course_id=course.id)


@login_required
def start_course(request, course_id):
    from courses.templatetags.date_filters import is_course_time_passed, is_course_start_time_reached
    import re

    course = get_object_or_404(Course, id=course_id)
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('my_courses')

    if is_course_time_passed(course):
        messages.error(request, 'Zamanı geçen dersler başlatılamaz.')
        return redirect('course_detail', course_id=course.id)

    if not is_course_start_time_reached(course):
        messages.error(request, 'Ders saati gelmeden ders başlatılamaz. Lütfen ders başlangıç saatini bekleyin.')
        return redirect('course_detail', course_id=course.id)

    # Eğer mevcut link placeholder ise, temizleyip yeniden oluşturmaya çalış
    if course.meet_link and not course.google_event_id:
        if re.match(r"^https?://meet\.google\.com/[a-z]{3}-[a-z]{4}-[a-z]{3}/?$", course.meet_link.strip()):
            course.meet_link = None

    if not course.meet_link:
        try:
            from courses.google_calendar_api import create_google_meet_link

            result = create_google_meet_link(
                course_name=course.name,
                course_date=course.course_date,
                course_time=course.schedule
            )

            if result and result.get('meet_link'):
                course.meet_link = result['meet_link']
                if result.get('event_id'):
                    course.google_event_id = result['event_id']
                messages.success(request, 'Ders başlatıldı ve Google Meet toplantısı oluşturuldu.')
            else:
                messages.error(
                    request,
                    "Google Meet toplantısı oluşturulamadı. "
                    "Admin panelinden 'Google'a Bağlan' ile OAuth bağlantısını tamamlayın veya dersi manuel Meet linki ile başlatın."
                )
                return redirect('course_detail', course_id=course.id)
        except Exception as e:
            logger.exception("start_course Google Meet hatası: %s", e)
            messages.error(
                request,
                f"Google Meet linki oluşturulamadı: {str(e)}. "
                "Admin panelinden 'Google'a Bağlan' ile OAuth bağlantısını tamamlayın."
            )
            return redirect('course_detail', course_id=course.id)

    course.is_live = True
    course.save()
    next_url = request.GET.get('next', reverse('course_detail', args=[course.id]))
    return redirect(next_url)


@login_required
def stop_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    if request.user.role != User.Roles.TEACHER or not course.is_teacher(request.user):
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('my_courses')

    if not course.is_live:
        messages.error(request, 'Sadece başlatılmış dersler bitirilebilir.')
        return redirect('course_detail', course_id=course.id)
    
    course.is_live = False
    course.is_finished = True
    course.save()
    messages.success(request, 'Ders başarıyla bitirildi.')
    
    next_url = request.GET.get('next', reverse('teacher_panel'))
    return redirect(next_url)


@login_required
def exam_list(request):
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    from courses.models import Exam
    from django.core.paginator import Paginator
    
    exams = Exam.objects.filter(created_by=request.user).select_related('course').order_by('-created_at')
    q = (request.GET.get('q') or '').strip()
    if q:
        exams = exams.filter(
            Q(title__icontains=q) | Q(course__name__icontains=q) | Q(course__code__icontains=q)
        )
    per_page = 25 if q else 10
    paginator = Paginator(exams, per_page)
    page_number = _safe_int(request.GET.get('page'), 1)
    page_obj = paginator.get_page(page_number)
    
    exams_with_stats = []
    for exam in page_obj:
        exams_with_stats.append({
            'exam': exam,
            'participants_count': exam.get_total_participants(),
            'average_score': exam.get_average_score(),
        })
    
    return render(request, 'courses/exam_list.html', {
        'exams_with_stats': exams_with_stats,
        'page_obj': page_obj,
        'search_query': q,
    })


@login_required
def create_exam(request):
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    from courses.models import Exam
    
    if request.method == 'POST':
        course_id = request.POST.get('course')
        title = request.POST.get('title')
        
        start_date_str = request.POST.get('start_date')
        duration_minutes = _safe_int(request.POST.get('duration'), 60)
        
        if not course_id or not title:
            messages.error(request, 'Lütfen tüm alanları doldurun.')
            return redirect('create_exam')
        
        course = get_object_or_404(Course, id=course_id, teacher=request.user)
        
        tr_timezone = ZoneInfo('Europe/Istanbul')
        now_aware = timezone.now().astimezone(tr_timezone)
        start_date = now_aware
        try:
            if start_date_str:
                naive_start = datetime.strptime(start_date_str, '%Y-%m-%dT%H:%M')
                start_date = timezone.make_aware(naive_start, tr_timezone)
        except ValueError:
            messages.warning(request, 'Tarih formatı hatası, varsayılan başlangıç kullanıldı.')
        end_date = start_date + timezone.timedelta(minutes=duration_minutes)
        
        # Sınav çakışması: aynı bölüm/sınıf için aynı saat aralığında başka sınav var mı?
        conflicting = _get_exam_conflict(course, start_date, end_date)
        if conflicting:
            messages.error(
                request,
                f'Sınav çakışması: "{course.allowed_department}" bölümü {course.allowed_grade}. sınıf için '
                f'{start_date.strftime("%d.%m.%Y %H:%M")}-{end_date.strftime("%d.%m.%Y %H:%M")} aralığında '
                f'zaten "{conflicting.title}" ({conflicting.course.name}) sınavı bulunuyor. '
                'Lütfen tarih/saat veya ders (bölüm/sınıf) değiştirin.'
            )
            courses = Course.objects.filter(teacher=request.user)
            start_iso = start_date.strftime('%Y-%m-%dT%H:%M')
            return render(request, 'courses/create_exam.html', {
                'courses': courses,
                'form_data': {
                    'course_id': course_id,
                    'title': request.POST.get('title', ''),
                    'description': request.POST.get('description', ''),
                    'total_questions': request.POST.get('total_questions', '10'),
                    'duration': request.POST.get('duration', '60'),
                    'passing_score': request.POST.get('passing_score', '50'),
                    'allow_going_back': request.POST.get('allow_going_back') in ('on', '1', 'true'),
                    'shuffle_questions': request.POST.get('shuffle_questions') in ('on', '1', 'true'),
                    'start_date_iso': start_iso,
                },
            })
        
        allow_going_back = request.POST.get('allow_going_back') in ('on', '1', 'true')
        shuffle_questions = request.POST.get('shuffle_questions') in ('on', '1', 'true')
        exam = Exam.objects.create(
            course=course,
            title=title,
            description=request.POST.get('description', ''),
            duration=_safe_int(request.POST.get('duration'), 60),
            total_questions=_safe_int(request.POST.get('total_questions'), 10),
            passing_score=_safe_int(request.POST.get('passing_score'), 50),
            allow_going_back=allow_going_back,
            shuffle_questions=shuffle_questions,
            start_date=start_date,
            end_date=end_date,
            created_by=request.user
        )
        
        messages.success(request, 'Sınav oluşturuldu.')
        return redirect('exam_detail', exam_id=exam.id)
    
    courses = Course.objects.filter(teacher=request.user)
    return render(request, 'courses/create_exam.html', {
        'courses': courses,
        'form_data': None,
    })


@login_required
def exam_edit(request, exam_id):
    """Sınav bilgilerini düzenle (soru ekleme sayfasından erişilebilir)."""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    from courses.models import Exam
    from django.utils import timezone
    exam = get_object_or_404(Exam, id=exam_id)
    if exam.created_by != request.user:
        messages.error(request, 'Bu sınavı düzenleme yetkiniz yok.')
        return redirect('exam_list')

    now = timezone.now()
    if now >= exam.start_date:
        messages.error(request, 'Başlamış veya zamanı geçen sınavlarda düzenleme yapılamaz.')
        return redirect('exam_detail', exam_id=exam.id)

    if request.method == 'POST':
        title = request.POST.get('title')
        if not title:
            messages.error(request, 'Sınav başlığı zorunludur.')
            return redirect('exam_edit', exam_id=exam.id)
        course_id = request.POST.get('course')
        course = get_object_or_404(Course, id=course_id, teacher=request.user)

        start_date_str = request.POST.get('start_date')
        duration_minutes = _safe_int(request.POST.get('duration'), exam.duration)
        tr_timezone = ZoneInfo('Europe/Istanbul')
        start_date = exam.start_date
        try:
            if start_date_str:
                naive_start = datetime.strptime(start_date_str, '%Y-%m-%dT%H:%M')
                start_date = timezone.make_aware(naive_start, tr_timezone)
        except ValueError:
            messages.warning(request, 'Tarih formatı hatalı, mevcut başlangıç korundu.')
        end_date = start_date + timezone.timedelta(minutes=duration_minutes)

        current_question_count = exam.questions.count()
        total_questions = _safe_int(request.POST.get('total_questions'), exam.total_questions)
        if total_questions < current_question_count:
            messages.error(request, f'Toplam soru sayısı en az eklenen soru sayısı ({current_question_count}) kadar olmalıdır.')
            return redirect('exam_edit', exam_id=exam.id)

        # Sınav çakışması: aynı bölüm/sınıf için aynı saat aralığında başka sınav var mı? (bu sınav hariç)
        conflicting = _get_exam_conflict(course, start_date, end_date, exclude_exam_id=exam.id)
        if conflicting:
            messages.error(
                request,
                f'Sınav çakışması: "{course.allowed_department}" bölümü {course.allowed_grade}. sınıf için '
                f'{start_date.strftime("%d.%m.%Y %H:%M")}-{end_date.strftime("%d.%m.%Y %H:%M")} aralığında '
                f'zaten "{conflicting.title}" ({conflicting.course.name}) sınavı bulunuyor. '
                'Lütfen tarih/saat veya ders (bölüm/sınıf) değiştirin.'
            )
            courses = Course.objects.filter(teacher=request.user)
            start_iso = start_date.strftime('%Y-%m-%dT%H:%M')
            return render(request, 'courses/exam_edit.html', {
                'exam': exam,
                'courses': courses,
                'start_date_iso': start_iso,
                'form_data': {
                    'course_id': course_id,
                    'title': title,
                    'description': request.POST.get('description', ''),
                    'total_questions': total_questions,
                    'duration': request.POST.get('duration', ''),
                    'passing_score': request.POST.get('passing_score', ''),
                    'allow_going_back': request.POST.get('allow_going_back') in ('on', '1', 'true'),
                    'shuffle_questions': request.POST.get('shuffle_questions') in ('on', '1', 'true'),
                },
            })

        allow_going_back = request.POST.get('allow_going_back') in ('on', '1', 'true')
        shuffle_questions = request.POST.get('shuffle_questions') in ('on', '1', 'true')
        exam.course = course
        exam.title = title.strip()
        exam.description = request.POST.get('description', '')
        exam.duration = _safe_int(request.POST.get('duration'), exam.duration)
        exam.total_questions = total_questions
        exam.passing_score = _safe_int(request.POST.get('passing_score'), exam.passing_score)
        exam.allow_going_back = allow_going_back
        exam.shuffle_questions = shuffle_questions
        exam.start_date = start_date
        exam.end_date = end_date
        exam.save()
        messages.success(request, 'Sınav bilgileri güncellendi.')
        return redirect('exam_detail', exam_id=exam.id)

    courses = Course.objects.filter(teacher=request.user)
    start_iso = exam.start_date.strftime('%Y-%m-%dT%H:%M')
    return render(request, 'courses/exam_edit.html', {
        'exam': exam,
        'courses': courses,
        'start_date_iso': start_iso,
    })


@login_required
def exam_detail(request, exam_id):
    from courses.models import Exam, Question, Answer
    from django.utils import timezone
    
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.user.role == User.Roles.TEACHER and exam.created_by != request.user:
        messages.error(request, 'Bu sınava erişim yetkiniz yok.')
        return redirect('exam_list')
    
    now = timezone.now()
    is_exam_passed = now > exam.end_date
    is_exam_started = now >= exam.start_date
    can_edit_exam_info = not is_exam_passed and not is_exam_started and request.user.role == User.Roles.TEACHER and exam.created_by == request.user

    questions = Question.objects.filter(exam=exam).order_by('order')

    if request.method == 'POST' and request.user.role == User.Roles.TEACHER:
        if is_exam_passed:
            messages.error(request, 'Zamanı geçen sınavlara soru eklenemez. Sadece mevcut sorular ve sonuçlar görüntülenebilir.')
            return redirect('exam_detail', exam_id=exam.id)

        action = request.POST.get('action')
        if action == 'delete_question':
            qid = request.POST.get('question_id')
            q = Question.objects.filter(exam=exam, id=qid).first()
            if q:
                q.delete()
                messages.success(request, 'Soru silindi.')
            return redirect('exam_detail', exam_id=exam.id)

        if questions.count() >= exam.total_questions:
            messages.error(request, f'Bu sınavda en fazla {exam.total_questions} soru ekleyebilirsiniz. Soru eklemek için mevcut bir soruyu silebilirsiniz.')
            return redirect('exam_detail', exam_id=exam.id)

        question_text = request.POST.get('question_text')
        question_image = request.FILES.get('question_image')
        question_points = _safe_int(request.POST.get('question_points'), 1)
        question_type = request.POST.get('question_type') or Question.QuestionType.MULTIPLE_CHOICE
        if question_type not in [Question.QuestionType.MULTIPLE_CHOICE, Question.QuestionType.TRUE_FALSE, Question.QuestionType.FILL_BLANK, Question.QuestionType.OPEN_ENDED]:
            question_type = Question.QuestionType.MULTIPLE_CHOICE
        answer_count = _safe_int(request.POST.get('answer_count'), 4)
        correct_answer_index = _safe_int(request.POST.get('correct_answer'), 0)

        if question_text:
            last_order = questions.order_by('-order').first()
            next_order = (last_order.order + 1) if last_order else 1

            question = Question.objects.create(
                exam=exam,
                question_type=question_type,
                question_text=question_text,
                question_image=question_image,
                points=question_points,
                order=next_order
            )

            if question_type == Question.QuestionType.TRUE_FALSE:
                Answer.objects.create(question=question, answer_text='Doğru', is_correct=(correct_answer_index == 0), order=1)
                Answer.objects.create(question=question, answer_text='Yanlış', is_correct=(correct_answer_index == 1), order=2)
            elif question_type == Question.QuestionType.FILL_BLANK:
                fill_text = (request.POST.get('fill_blank_answer') or '').strip() or (request.POST.get('answer_text_0') or '').strip()
                if fill_text:
                    Answer.objects.create(question=question, answer_text=fill_text, is_correct=True, order=1)
            elif question_type == Question.QuestionType.OPEN_ENDED:
                pass  # Açık uçlu soruda şık yok; hoca sonradan puanlar.
            else:
                for i in range(answer_count):
                    answer_text = request.POST.get(f'answer_text_{i}')
                    if answer_text:
                        Answer.objects.create(
                            question=question,
                            answer_text=answer_text,
                            is_correct=(i == correct_answer_index),
                            order=i + 1
                        )

            messages.success(request, 'Soru başarıyla eklendi.')
            return redirect('exam_detail', exam_id=exam.id)

    remaining_questions = max(0, exam.total_questions - questions.count())

    return render(request, 'courses/exam_detail.html', {
        'exam': exam,
        'questions': questions,
        'is_exam_passed': is_exam_passed,
        'is_exam_started': is_exam_started,
        'can_edit_exam_info': can_edit_exam_info,
        'remaining_questions': remaining_questions,
    })


@login_required
def exam_question_edit(request, exam_id, question_id):
    """Sınav sorusunu düzenle"""
    from courses.models import Exam, Question, Answer
    from django.utils import timezone

    exam = get_object_or_404(Exam, id=exam_id)
    if request.user.role != User.Roles.TEACHER or exam.created_by != request.user:
        messages.error(request, 'Bu sınava erişim yetkiniz yok.')
        return redirect('exam_list')

    now = timezone.now()
    if now >= exam.start_date:
        messages.error(request, 'Başlamış veya zamanı geçen sınavlarda soru düzenlenemez.')
        return redirect('exam_detail', exam_id=exam.id)

    question = get_object_or_404(Question, id=question_id, exam=exam)
    answers = list(question.answers.order_by('order'))

    if request.method == 'POST':
        question.question_text = request.POST.get('question_text', '').strip()
        question.points = _safe_int(request.POST.get('question_points'), 1)
        if request.FILES.get('question_image') is not None:
            question.question_image = request.FILES.get('question_image')
        question.save()

        question.answers.all().delete()
        qtype = question.question_type

        if qtype == Question.QuestionType.TRUE_FALSE:
            correct_index = _safe_int(request.POST.get('correct_answer'), 0)
            Answer.objects.create(question=question, answer_text='Doğru', is_correct=(correct_index == 0), order=1)
            Answer.objects.create(question=question, answer_text='Yanlış', is_correct=(correct_index == 1), order=2)
        elif qtype == Question.QuestionType.FILL_BLANK:
            fill_text = (request.POST.get('fill_blank_answer') or '').strip() or (request.POST.get('answer_text_0') or '').strip()
            if fill_text:
                Answer.objects.create(question=question, answer_text=fill_text, is_correct=True, order=1)
        elif qtype == Question.QuestionType.OPEN_ENDED:
            pass  # Açık uçlu: şık yok
        else:
            answer_count = _safe_int(request.POST.get('answer_count'), len(answers))
            correct_index = _safe_int(request.POST.get('correct_answer'), 0)
            for i in range(answer_count):
                at = (request.POST.get(f'answer_text_{i}') or '').strip()
                if at:
                    Answer.objects.create(
                        question=question,
                        answer_text=at,
                        is_correct=(i == correct_index),
                        order=i + 1
                    )
        messages.success(request, 'Soru güncellendi.')
        return redirect('exam_detail', exam_id=exam.id)

    correct_tf_index = 0
    if question.question_type == Question.QuestionType.TRUE_FALSE and len(answers) >= 2 and answers[1].is_correct:
        correct_tf_index = 1

    return render(request, 'courses/exam_question_edit.html', {
        'exam': exam,
        'question': question,
        'answers': answers,
        'correct_tf_index': correct_tf_index,
    })


@login_required
def exam_results(request, exam_id):
    from courses.models import Exam, ExamResult, Notification
    from django.core.paginator import Paginator
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)

    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')

    now = timezone.now()
    exam_ended = now > exam.end_date

    if request.method == 'POST' and request.POST.get('action') == 'publish_results':
        if not exam_ended:
            messages.error(request, 'Sonuçlar ancak sınav süresi bittikten sonra yayınlanabilir.')
            return redirect('exam_results', exam_id=exam.id)
        updated = ExamResult.objects.filter(exam=exam).update(results_published=True)
        for result in ExamResult.objects.filter(exam=exam).select_related('student'):
            Notification.objects.create(
                user=result.student,
                message=f'"{exam.title}" sınavının sonuçları açıklandı.',
                url=reverse('exam_result_view', args=[exam.id])
            )
        messages.success(request, f'Sonuçlar yayınlandı. {updated} öğrenciye bildirim gönderildi.')
        return redirect('exam_results', exam_id=exam.id)

    results_qs = ExamResult.objects.filter(exam=exam).select_related('student').order_by('-score')
    per_page = getattr(settings, 'PAGINATION_RESULTS_PER_PAGE', 50)
    paginator = Paginator(results_qs, per_page)
    page_number = _safe_int(request.GET.get('page'), 1)
    results_page = paginator.get_page(page_number)
    all_published = results_qs.exists() and not results_qs.filter(results_published=False).exists()

    return render(request, 'courses/exam_results.html', {
        'exam': exam,
        'results': results_page,
        'page_obj': results_page,
        'all_results_published': all_published,
        'has_any_result': results_qs.exists(),
        'exam_ended': exam_ended,
    })


@login_required
def exam_results_download(request, exam_id):
    """Akademisyen: Sınav sonuçlarını Word belgesi olarak indirir (diğer Word indirmeleriyle aynı format)."""
    from courses.models import Exam, ExamResult
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    if request.user.role != User.Roles.TEACHER:
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    results = ExamResult.objects.filter(exam=exam).select_related('student').order_by('-score')
    headers = ['#', 'Öğrenci', 'E-posta', 'Puan (%)', 'Doğru', 'Yanlış', 'Durum', 'Tamamlanma']
    rows = []
    for i, r in enumerate(results, 1):
        rows.append([
            str(i),
            r.student.get_full_name() or r.student.email or '',
            r.student.email or '',
            str(r.score),
            str(r.correct_answers),
            str(r.wrong_answers),
            'Geçti' if r.is_passed else 'Kaldı',
            r.completed_at.strftime('%d.%m.%Y %H:%M') if r.completed_at else '-',
        ])
    ders = _safe_filename_part(exam.course.name, 30)
    sinav = _safe_filename_part(exam.title, 40)
    return _docx_professional_table_response(
        f'Sinav_Sonuclari_{ders}_{sinav}.docx',
        f'Sınav Sonuçları — {exam.title}',
        headers,
        rows,
        subtitle=f'Ders: {exam.course.name} — Sınav: {exam.title}',
    )


@login_required
def exam_result_grade(request, exam_id, result_id):
    """Hoca: Öğrenci sonucunu görüntüle, açık uçlu sorulara puan ver, kaydet."""
    from courses.models import Exam, ExamResult, Question, StudentAnswer
    from decimal import Decimal, InvalidOperation

    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')

    result = get_object_or_404(ExamResult, id=result_id, exam=exam)
    questions = Question.objects.filter(exam=exam).order_by('order')
    student_answers = {sa.question_id: sa for sa in StudentAnswer.objects.filter(exam_result=result).select_related('question')}

    if request.method == 'POST':
        for question in questions:
            sa = student_answers.get(question.id)
            if not sa or question.question_type != Question.QuestionType.OPEN_ENDED:
                continue
            raw = request.POST.get(f'points_{sa.id}')
            if raw is None or raw == '':
                continue
            try:
                val = Decimal(str(raw).strip().replace(',', '.'))
                if val < 0:
                    val = Decimal('0')
                if val > question.points:
                    val = Decimal(str(question.points))
                sa.points_given = val
                sa.save(update_fields=['points_given'])
            except (InvalidOperation, ValueError):
                pass
        result.recalculate_score_from_answers()
        messages.success(request, 'Puanlar kaydedildi ve sonuç güncellendi.')
        return redirect('exam_results', exam_id=exam.id)

    rows = []
    for question in questions:
        sa = student_answers.get(question.id)
        rows.append({
            'question': question,
            'student_answer': sa,
            'is_open_ended': question.question_type == Question.QuestionType.OPEN_ENDED,
        })

    return render(request, 'courses/exam_result_grade.html', {
        'exam': exam,
        'result': result,
        'rows': rows,
    })


# ---------- Ödev (Assignment) view'ları ----------


@login_required
def assignment_announcement(request):
    """Ödevler kısmından hedef kitle duyurusu: seçili bölüm ve sınıflara duyuru mesajı gider (bildirim)."""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    all_departments = _departments_for_teacher(request.user)
    all_grades = [(i, f'{i}. Sınıf') for i in range(1, 7)]
    if request.method == 'POST':
        departments = request.POST.getlist('departments')
        grades = [int(x) for x in request.POST.getlist('grades') if x.isdigit()]
        message = (request.POST.get('message') or '').strip()
        if not message:
            messages.error(request, 'Duyuru metni gerekli.')
            return render(request, 'courses/assignment_announcement.html', {
                'all_departments': all_departments,
                'all_grades': all_grades,
            })
        if not departments and not grades:
            messages.error(request, 'En az bir bölüm veya sınıf seçin.')
            return render(request, 'courses/assignment_announcement.html', {
                'all_departments': all_departments,
                'all_grades': all_grades,
            })
        if not _teacher_department_check(request.user, departments):
            messages.error(request, 'Seçtiğiniz bölümlerden biri size atanmamış. Sadece sorumlu olduğunuz bölümleri seçebilirsiniz.')
            return render(request, 'courses/assignment_announcement.html', {
                'all_departments': all_departments,
                'all_grades': all_grades,
            })
        qs = User.objects.filter(role__in=[User.Roles.STUDENT, User.Roles.GUEST_STUDENT])
        try:
            qs = qs.filter(profile__isnull=False)
            if departments:
                qs = qs.filter(profile__department__in=departments)
            if grades:
                qs = qs.filter(profile__grade__in=grades)
            users = list(qs.distinct())
        except Exception as e:
            logger.warning("assignment_announcement hedef kitle filtresi hatası: %s", e, exc_info=True)
            users = []
        # Kayıt: ödev duyurusu modeline yaz (adminde görünsün)
        AssignmentAnnouncement.objects.create(
            title='',
            message=message,
            created_by=request.user,
            target_departments=departments,
            target_grades=grades,
        )
        for u in users:
            Notification.objects.create(
                user=u,
                message=message[:250],
                url='/kurs/odevlerim/',
            )
        messages.success(request, f'Duyuru {len(users)} öğrenciye gönderildi.')
        return redirect('assignment_list')
    return render(request, 'courses/assignment_announcement.html', {
        'all_departments': all_departments,
        'all_grades': all_grades,
    })


@login_required
def assignment_list(request, course_id=None):
    """Akademisyen: ders bazlı veya tüm ödevler listesi (ders + kişi bazlı)."""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    from courses.models import Assignment
    from django.core.paginator import Paginator
    from django.db.models import Q

    courses_qs = Course.objects.filter(teacher=request.user)
    if course_id:
        course = get_object_or_404(Course, id=course_id, teacher=request.user)
        assignments_qs = Assignment.objects.filter(course=course).select_related('course', 'created_by').order_by('-end_date')
    else:
        course = None
        assignments_qs = Assignment.objects.filter(
            Q(course__teacher=request.user) | Q(course__isnull=True, created_by=request.user)
        ).select_related('course', 'created_by').order_by('-end_date')

    q = (request.GET.get('q') or '').strip()[:100]
    if q:
        if course_id:
            assignments_qs = assignments_qs.filter(title__icontains=q)
        else:
            assignments_qs = assignments_qs.filter(
                Q(title__icontains=q) | Q(course__name__icontains=q) | Q(course__code__icontains=q)
            )

    per_page = 25 if q else getattr(settings, 'PAGINATION_RESULTS_PER_PAGE', 20)
    paginator = Paginator(assignments_qs, per_page)
    page_num = _safe_int(request.GET.get('page'), 1)
    page_obj = paginator.get_page(page_num)
    now = timezone.now()

    return render(request, 'courses/assignment_list.html', {
        'course': course,
        'assignments': page_obj.object_list,
        'page_obj': page_obj,
        'now': now,
        'search_query': q,
    })


@login_required
def assignment_create(request, course_id):
    """Akademisyen: ödev oluştur + materyal yükle, öğrencilere bildirim."""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    from courses.models import Assignment, AssignmentMaterial
    from courses.forms import AssignmentForm, AssignmentMaterialForm

    course = get_object_or_404(Course, id=course_id, teacher=request.user)

    if request.method == 'POST':
        form = AssignmentForm(request.POST)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.course = course
            assignment.created_by = request.user
            assignment.save()
            # Materyaller: request.FILES.getlist('material_files')
            for f in request.FILES.getlist('material_files') or []:
                mat = AssignmentMaterial(assignment=assignment, file=f, uploaded_by=request.user)
                mat.title = (f.name or 'Dosya')[:200]
                mat.save()
            # Öğrencilere bildirim
            for enroll in Enrollment.objects.filter(course=course, status=Enrollment.Status.APPROVED).select_related('user'):
                Notification.objects.create(
                    user=enroll.user,
                    message=f'"{course.name}" dersinde yeni ödev: {assignment.title}. Teslim son: {assignment.end_date.strftime("%d.%m.%Y %H:%M")}',
                    url=reverse('assignment_detail_student', args=[assignment.id]),
                )
            messages.success(request, 'Ödev oluşturuldu ve öğrencilere bildirim gönderildi.')
            return redirect('assignment_detail_teacher', assignment_id=assignment.id)
    else:
        form = AssignmentForm()

    return render(request, 'courses/assignment_create.html', {
        'form': form,
        'course': course,
    })


@login_required
def assignment_create_person(request):
    """Akademisyen: kişi bazlı ödev (birden fazla bölüm ve sınıf seçilir)."""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    from courses.models import Assignment, AssignmentMaterial
    from courses.forms import AssignmentForm

    all_departments = _departments_for_teacher(request.user)
    all_grades = [(i, f'{i}. Sınıf') for i in range(1, 7)]

    if request.method == 'POST':
        departments = request.POST.getlist('departments')
        grades = [int(x) for x in request.POST.getlist('grades') if x.isdigit()]
        if not departments and not grades:
            messages.error(request, 'En az bir bölüm veya sınıf seçin.')
            return render(request, 'courses/assignment_create_person.html', {
                'form': AssignmentForm(request.POST),
                'all_departments': all_departments,
                'all_grades': all_grades,
            })
        if not _teacher_department_check(request.user, departments):
            messages.error(request, 'Seçtiğiniz bölümlerden biri size atanmamış. Sadece sorumlu olduğunuz bölümleri seçebilirsiniz.')
            return render(request, 'courses/assignment_create_person.html', {
                'form': AssignmentForm(request.POST),
                'all_departments': all_departments,
                'all_grades': all_grades,
            })
        form = AssignmentForm(request.POST)
        if not form.is_valid():
            return render(request, 'courses/assignment_create_person.html', {
                'form': form,
                'all_departments': all_departments,
                'all_grades': all_grades,
            })
        assignment = form.save(commit=False)
        assignment.course = None
        assignment.created_by = request.user
        assignment.target_departments = departments or []
        assignment.target_grades = grades or []
        assignment.save()
        for f in request.FILES.getlist('material_files') or []:
            mat = AssignmentMaterial(assignment=assignment, file=f, uploaded_by=request.user)
            mat.title = (f.name or 'Dosya')[:200]
            mat.save()
        qs = User.objects.filter(role__in=[User.Roles.STUDENT, User.Roles.GUEST_STUDENT]).filter(profile__isnull=False)
        if departments:
            qs = qs.filter(profile__department__in=departments)
        if grades:
            qs = qs.filter(profile__grade__in=grades)
        target_users = list(qs.distinct())
        for u in target_users:
            Notification.objects.create(
                user=u,
                message=f'Yeni ödev: {assignment.title}. Teslim son: {assignment.end_date.strftime("%d.%m.%Y %H:%M")}',
                url=reverse('assignment_detail_student', args=[assignment.id]),
            )
        messages.success(request, f'Ödev oluşturuldu; {len(target_users)} öğrenciye bildirim gönderildi.')
        return redirect('assignment_detail_teacher', assignment_id=assignment.id)
    else:
        form = AssignmentForm()

    return render(request, 'courses/assignment_create_person.html', {
        'form': form,
        'all_departments': all_departments,
        'all_grades': all_grades,
    })


@login_required
def assignment_edit(request, assignment_id):
    """Akademisyen: ödev düzenle + materyal ekle/sil."""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    from courses.models import Assignment, AssignmentMaterial
    from courses.forms import AssignmentForm, AssignmentMaterialForm

    assignment = get_object_or_404(Assignment, id=assignment_id)
    if assignment.course and not assignment.course.is_teacher(request.user):
        raise Http404
    if not assignment.course and assignment.created_by != request.user:
        raise Http404
    course = assignment.course

    if request.method == 'POST':
        if request.POST.get('action') == 'delete_material':
            mat_id = request.POST.get('material_id')
            mat = AssignmentMaterial.objects.filter(id=mat_id, assignment=assignment).first()
            if mat:
                mat.delete()
                messages.success(request, 'Materyal silindi.')
            return redirect('assignment_edit', assignment_id=assignment.id)
        if request.POST.get('action') == 'add_material':
            f = request.FILES.get('material_file')
            if f:
                mat = AssignmentMaterial(assignment=assignment, file=f, uploaded_by=request.user)
                mat.title = (request.POST.get('material_title') or f.name or 'Dosya')[:200]
                mat.save()
                messages.success(request, 'Materyal eklendi.')
            return redirect('assignment_edit', assignment_id=assignment.id)
        form = AssignmentForm(request.POST, instance=assignment)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ödev güncellendi.')
            return redirect('assignment_detail_teacher', assignment_id=assignment.id)
    else:
        form = AssignmentForm(instance=assignment)

    materials = assignment.materials.all().order_by('uploaded_at')
    return render(request, 'courses/assignment_edit.html', {
        'form': form,
        'assignment': assignment,
        'course': course,
        'materials': materials,
    })


@login_required
def assignment_detail_teacher(request, assignment_id):
    """Akademisyen: ödev detayı ve teslim listesi."""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    from courses.models import Assignment, AssignmentSubmission

    assignment = get_object_or_404(Assignment, id=assignment_id)
    if assignment.course and not assignment.course.is_teacher(request.user):
        raise Http404
    if not assignment.course and assignment.created_by != request.user:
        raise Http404
    submissions = AssignmentSubmission.objects.filter(assignment=assignment).select_related('student').prefetch_related('files').order_by('-submitted_at')
    materials = assignment.materials.all().order_by('uploaded_at')

    return render(request, 'courses/assignment_detail_teacher.html', {
        'assignment': assignment,
        'course': assignment.course,
        'submissions': submissions,
        'materials': materials,
    })


def _student_can_see_assignment(assignment, user):
    """Öğrencinin bu ödevi görebilmesi (ders kaydı veya kişi bazlı hedef)."""
    if assignment.course_id:
        return Enrollment.objects.filter(
            user=user, course=assignment.course, status=Enrollment.Status.APPROVED
        ).exists()
    if not getattr(user, 'profile', None):
        return False
    depts = assignment.target_departments or []
    grades = assignment.target_grades or []
    if depts and user.profile.department not in depts:
        return False
    if grades and user.profile.grade not in grades:
        return False
    return True


@login_required
def assignment_list_student(request):
    """Öğrenci: ödevlerim listesi (ders + kişi bazlı)."""
    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        return redirect('my_courses')
    from courses.models import Assignment, AssignmentSubmission
    from django.core.paginator import Paginator
    from django.db.models import Q

    enrollments = Enrollment.objects.filter(user=request.user, status=Enrollment.Status.APPROVED).values_list('course_id', flat=True)
    course_ids = list(enrollments)
    assignments_qs = Assignment.objects.filter(
        Q(course_id__in=course_ids) | Q(course__isnull=True)
    ).select_related('course').order_by('-end_date')
    now = timezone.now()

    list_all = list(assignments_qs)
    list_filtered = [a for a in list_all if _student_can_see_assignment(a, request.user)]
    q = (request.GET.get('q') or '').strip()[:100]
    if q:
        q_lower = q.lower()
        list_filtered = [
            a for a in list_filtered
            if q_lower in (a.title or '').lower()
            or (a.course and (q_lower in (a.course.name or '').lower() or q_lower in (a.course.code or '').lower()))
        ]
    per_page = 25 if q else 15
    paginator = Paginator(list_filtered, per_page)
    page_num = _safe_int(request.GET.get('page'), 1)
    page_obj = paginator.get_page(page_num)
    list_assignments = list(page_obj.object_list)
    aid_list = [a.id for a in list_assignments]
    my_submissions = {s.assignment_id: s for s in AssignmentSubmission.objects.filter(assignment_id__in=aid_list, student=request.user)}
    assignments_with_sub = [{'assignment': a, 'submission': my_submissions.get(a.id)} for a in list_assignments]

    return render(request, 'courses/assignment_list_student.html', {
        'assignments_with_sub': assignments_with_sub,
        'page_obj': page_obj,
        'now': now,
        'search_query': q,
    })


@login_required
def assignment_detail_student(request, assignment_id):
    """Öğrenci: ödev detayı, kısıtlar ve teslim formu."""
    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        return redirect('my_courses')
    from courses.models import Assignment, AssignmentSubmission, AssignmentSubmissionFile

    assignment = get_object_or_404(Assignment, id=assignment_id)
    course = assignment.course
    if assignment.course_id:
        if not Enrollment.objects.filter(user=request.user, course=course, status=Enrollment.Status.APPROVED).exists():
            messages.error(request, 'Bu derse kayıtlı değilsiniz.')
            return redirect('assignment_list_student')
    else:
        if not _student_can_see_assignment(assignment, request.user):
            messages.error(request, 'Bu ödeve erişim yetkiniz yok.')
            return redirect('assignment_list_student')

    now = timezone.now()
    submission = AssignmentSubmission.objects.filter(assignment=assignment, student=request.user).first()
    materials = assignment.materials.all().order_by('uploaded_at')
    can_submit = assignment.start_date <= now <= assignment.end_date

    # Teslim gönder
    if request.method == 'POST' and can_submit:
        allowed = assignment.get_allowed_extensions_list()
        max_bytes = assignment.max_file_size_bytes()
        max_count = assignment.max_file_count
        files = request.FILES.getlist('submission_files') or []
        if len(files) > max_count:
            messages.error(request, f'En fazla {max_count} dosya yükleyebilirsiniz.')
        else:
            for f in files:
                ext = os.path.splitext(f.name)[1].lower()
                if allowed and ext not in allowed:
                    messages.error(request, f'İzin verilmeyen dosya türü: {ext}. İzin verilenler: {", ".join(allowed)}')
                    break
                if f.size > max_bytes:
                    messages.error(request, f'Dosya boyutu {assignment.max_file_size_mb} MB sınırını aşıyor: {f.name}')
                    break
            else:
                if not submission:
                    submission = AssignmentSubmission(assignment=assignment, student=request.user, status=AssignmentSubmission.Status.DRAFT)
                    submission.save()
                submission.files.all().delete()
                for f in files:
                    AssignmentSubmissionFile.objects.create(submission=submission, file=f)
                submission.status = AssignmentSubmission.Status.SUBMITTED
                submission.submitted_at = timezone.now()
                submission.save()
                messages.success(request, 'Ödeviniz teslim edildi.')
                return redirect('assignment_detail_student', assignment_id=assignment.id)

    return render(request, 'courses/assignment_detail_student.html', {
        'assignment': assignment,
        'course': course,
        'submission': submission,
        'materials': materials,
        'can_submit': can_submit,
        'now': now,
    })


def _assignment_material_can_download(request, material):
    """Ödev materyalini bu kullanıcı indirebilir mi?"""
    assignment = material.assignment
    course = assignment.course
    if request.user.role == User.Roles.TEACHER:
        if course and course.is_teacher(request.user):
            return True
        if not course and assignment.created_by_id == request.user.id:
            return True
    if request.user.role in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        if course and Enrollment.objects.filter(user=request.user, course=course, status=Enrollment.Status.APPROVED).exists():
            return True
        if not course and _student_can_see_assignment(assignment, request.user):
            return True
    return False


@login_required
def assignment_download_material(request, material_id):
    """Ödev materyalini indir (hocanın eklediği); indirme kaydı oluşturulur."""
    from courses.models import AssignmentMaterial, AssignmentMaterialDownload
    material = get_object_or_404(AssignmentMaterial, id=material_id)
    if not _assignment_material_can_download(request, material):
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    ip = (request.META.get('HTTP_X_FORWARDED_FOR') or request.META.get('REMOTE_ADDR') or '').split(',')[0].strip()[:45]
    user_agent = (request.META.get('HTTP_USER_AGENT') or '')[:500]
    AssignmentMaterialDownload.objects.create(
        material=material, user=request.user, ip_address=ip, user_agent=user_agent
    )
    return serve_file(material.file, force_download=(request.GET.get('download') == '1'))


@login_required
def assignment_download_submission_file(request, file_id):
    """Hoca: öğrenci teslim dosyasını görüntüle (yeni sekmede) veya ?download=1 ile indir."""
    from courses.models import AssignmentSubmissionFile
    subfile = get_object_or_404(AssignmentSubmissionFile, id=file_id)
    assignment = subfile.submission.assignment
    if request.user.role != User.Roles.TEACHER:
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    course = assignment.course
    is_owner = (course and course.is_teacher(request.user)) or (not course and assignment.created_by_id == request.user.id)
    if not is_owner:
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    return serve_file(subfile.file, force_download=(request.GET.get('download') == '1'))


def _assignment_material_teacher_can_manage(material, user):
    """Akademisyen bu ödev materyalinin indirenler listesini görebilir mi?"""
    if user.role != User.Roles.TEACHER:
        return False
    assignment = material.assignment
    course = assignment.course
    return (course and course.is_teacher(user)) or (not course and assignment.created_by_id == user.id)


@login_required
def assignment_material_download_logs(request, material_id):
    """Akademisyen: Ödev materyalini indirenlerin listesi."""
    from courses.models import AssignmentMaterial, AssignmentMaterialDownload
    material = get_object_or_404(AssignmentMaterial, id=material_id)
    if not _assignment_material_teacher_can_manage(material, request.user):
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    logs = AssignmentMaterialDownload.objects.filter(material=material).select_related('user').order_by('-downloaded_at')
    assignment = material.assignment
    course = assignment.course
    return render(request, 'courses/assignment_material_download_logs.html', {
        'material': material,
        'assignment': assignment,
        'course': course,
        'logs': logs,
    })


@login_required
def assignment_material_download_logs_download(request, material_id):
    """Akademisyen: Ödev materyalini indirenler listesini Word olarak indir (logo, kurum adı, tablo)."""
    from courses.models import AssignmentMaterial, AssignmentMaterialDownload
    material = get_object_or_404(AssignmentMaterial, id=material_id)
    if not _assignment_material_teacher_can_manage(material, request.user):
        return HttpResponseForbidden('Erişim yetkiniz yok.')
    logs = AssignmentMaterialDownload.objects.filter(material=material).select_related('user').order_by('-downloaded_at')
    headers = ['#', 'Öğrenci / Kullanıcı', 'E-posta', 'İndirme Tarihi', 'IP Adresi', 'Tarayıcı/Cihaz']
    rows = []
    for i, log in enumerate(logs, 1):
        rows.append([
            str(i),
            log.user.get_full_name() or log.user.username or '',
            log.user.email or '',
            log.downloaded_at.strftime('%d.%m.%Y %H:%M') if log.downloaded_at else '',
            log.ip_address or '',
            (log.user_agent or '')[:400],
        ])
    odev = _safe_filename_part(material.assignment.title, 35)
    materyal = _safe_filename_part(material.title or material.file.name or 'materyal', 35)
    subtitle = f'Ödev: {material.assignment.title} — Materyal: {material.title or material.file.name}'
    if material.assignment.course:
        subtitle = f'Ders: {material.assignment.course.name} — ' + subtitle
    return _docx_professional_table_response(
        f'Odev_Materyal_Indirenler_{odev}_{materyal}.docx',
        f'Ödev Materyali İndirenler — {material.title or material.file.name}',
        headers,
        rows,
        subtitle=subtitle,
    )


@login_required
def student_exam_list(request):
    """Öğrenci sınav listesi"""
    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        return redirect('my_courses')
    
    from courses.models import Exam, Enrollment, ExamResult
    from django.utils import timezone
    from django.core.paginator import Paginator
    
    # Öğrencinin kayıtlı olduğu dersler
    enrollments = Enrollment.objects.filter(
        user=request.user,
        status=Enrollment.Status.APPROVED
    ).values_list('course_id', flat=True)
    
    # Sınavları DB'de sayfala (binlerce sınavda bellek tasarrufu)
    now = timezone.now()
    exams_qs = Exam.objects.filter(
        course_id__in=enrollments
    ).select_related('course').order_by('-start_date')
    
    q = (request.GET.get('q') or '').strip()
    if q:
        exams_qs = exams_qs.filter(
            Q(title__icontains=q) | Q(course__name__icontains=q) | Q(course__code__icontains=q)
        )
    per_page = 25 if q else 10
    paginator_exams = Paginator(exams_qs, per_page)
    page_number = _safe_int(request.GET.get('page'), 1)
    exams_page = paginator_exams.get_page(page_number)

    # Sadece bu sayfadaki sınavlar için sonuçları çek
    exam_ids = [e.id for e in exams_page]
    exam_results_qs = ExamResult.objects.filter(student=request.user, exam_id__in=exam_ids)
    exam_results = {r.exam_id: r for r in exam_results_qs}
    
    exams_with_status = []
    for exam in exams_page:
        result = exam_results.get(exam.id)
        is_future = now < exam.start_date
        is_passed = now > exam.end_date
        can_take = (result is None) and (exam.start_date <= now <= exam.end_date)
        can_view_result = (result is not None) and is_passed and (result.results_published if result else False)
        status_message = ""
        if result:
            status_message = "Sonuçlar Açıklandı" if (is_passed and result.results_published) else "Sonuçlar Bekleniyor"
        elif is_passed:
            status_message = "Sınavı Çözmediniz / Süre Doldu"
        elif is_future:
            status_message = "Başlamadı"
        else:
            status_message = "Devam Ediyor"
        exams_with_status.append({
            'exam': exam,
            'result': result,
            'can_take': can_take,
            'is_future': is_future,
            'is_passed': is_passed,
            'can_view_result': can_view_result,
            'status_message': status_message
        })
    
    return render(request, 'courses/student_exam_list.html', {
        'exams_with_status': exams_with_status,
        'page_obj': exams_page,
        'search_query': q,
    })

@login_required
def take_exam(request, exam_id):
    """Sınavı çöz"""
    from courses.models import Exam, Question, ExamResult, StudentAnswer
    from courses.models import Enrollment
    from django.utils import timezone
    
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        return redirect('my_courses')
    
    enrollment = Enrollment.objects.filter(
        user=request.user,
        course=exam.course,
        status=Enrollment.Status.APPROVED
    ).exists()
    
    if not enrollment:
        messages.error(request, 'Bu sınava erişim yetkiniz yok.')
        return redirect('student_exam_list')
    
    now = timezone.now()
    
    if now < exam.start_date:
        messages.error(request, 'Sınav henüz başlamadı.')
        return redirect('student_exam_list')
    
    if now > exam.end_date:
        messages.error(request, 'Sınav süresi dolmuştur.')
        # is_active güncellemesi update_exam_active_status management command (cron) ile yapılır
        return redirect('student_exam_list')
    
    existing_result = ExamResult.objects.filter(exam=exam, student=request.user).first()
    if existing_result:
        return redirect('exam_result_view', exam_id=exam.id)
    
    questions = list(Question.objects.filter(exam=exam).order_by('order').prefetch_related('answers'))
    if getattr(exam, 'shuffle_questions', False):
        import random
        random.shuffle(questions)
    
    if request.method == 'POST':
        # Süre bitince veya "Sınavı Bitir" ile gönderilen cevaplar
        correct = 0
        wrong = 0
        total = len(questions)
        answers_to_create = []

        has_open_ended = any(q.question_type == Question.QuestionType.OPEN_ENDED for q in questions)

        for question in questions:
            selected_answer = None
            text_answer = ''
            is_correct = False

            if question.question_type == Question.QuestionType.FILL_BLANK:
                text_answer = (request.POST.get(f'question_{question.id}_text') or '').strip()
                if text_answer:
                    correct_ans = question.answers.filter(is_correct=True).first()
                    if correct_ans:
                        expected = (correct_ans.answer_text or '').strip().lower()
                        given = text_answer.lower().strip()
                        is_correct = expected == given
                    if is_correct:
                        correct += 1
                    else:
                        wrong += 1
                    answers_to_create.append({
                        'question': question,
                        'selected_answer': None,
                        'text_answer': text_answer,
                        'is_correct': is_correct
                    })
            elif question.question_type == Question.QuestionType.OPEN_ENDED:
                text_answer = (request.POST.get(f'question_{question.id}_text') or '').strip()
                answers_to_create.append({
                    'question': question,
                    'selected_answer': None,
                    'text_answer': text_answer,
                    'is_correct': False,
                })
            else:
                answer_id = request.POST.get(f'question_{question.id}')
                if answer_id:
                    selected_answer = question.answers.filter(id=answer_id).first()
                    is_correct = selected_answer.is_correct if selected_answer else False
                    if is_correct:
                        correct += 1
                    else:
                        wrong += 1
                    answers_to_create.append({
                        'question': question,
                        'selected_answer': selected_answer,
                        'text_answer': '',
                        'is_correct': is_correct
                    })

        if has_open_ended:
            score = 0
            is_passed = False
        else:
            score = int((correct / total * 100) if total > 0 else 0)
            is_passed = score >= exam.passing_score

        result = ExamResult.objects.create(
            exam=exam,
            student=request.user,
            score=score,
            correct_answers=correct,
            wrong_answers=wrong,
            total_questions=total,
            is_passed=is_passed,
            completed_at=timezone.now()
        )

        for ans_data in answers_to_create:
            StudentAnswer.objects.create(
                exam_result=result,
                question=ans_data['question'],
                selected_answer=ans_data['selected_answer'],
                text_answer=ans_data.get('text_answer', ''),
                is_correct=ans_data['is_correct']
            )

        if has_open_ended:
            result.recalculate_score_from_answers()

        return redirect('exam_result_view', exam_id=exam.id)
    
    remaining_time = int((exam.end_date - now).total_seconds())
    remaining_time = max(0, remaining_time)
    
    return render(request, 'courses/take_exam.html', {
        'exam': exam,
        'questions': questions,
        'remaining_time': remaining_time
    })


@login_required
def exam_result_view(request, exam_id):
    from courses.models import Exam, ExamResult, Question, StudentAnswer
    from django.utils import timezone
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        return redirect('my_courses')
    
    now = timezone.now()
    result = ExamResult.objects.filter(exam=exam, student=request.user).first()
    
    if not result:
        if now <= exam.end_date:
            messages.error(request, 'Sınav sonuçları henüz görüntülenemez. Sınav süresi bitince sonuçlar görüntülenebilir.')
            return redirect('student_exam_list')
        messages.error(request, 'Bu sınav için sonuç bulunamadı.')
        return redirect('student_exam_list')
        
    if now <= exam.end_date:
        messages.success(request, 'Sınavınız başarıyla kaydedildi. Sonuçlar sınav süresi dolduktan sonra görüntülenebilir.')
        return redirect('student_exam_list')

    if not result.results_published:
        return render(request, 'courses/exam_result_view.html', {
            'exam': exam,
            'result': result,
            'results_published': False,
            'questions_with_answers': [],
        })

    questions = Question.objects.filter(exam=exam).order_by('order').prefetch_related('answers')
    student_answers = {sa.question_id: sa for sa in StudentAnswer.objects.filter(exam_result=result).select_related('selected_answer')}
    
    questions_with_answers = []
    for question in questions:
        student_answer = student_answers.get(question.id)
        questions_with_answers.append({
            'question': question,
            'student_answer': student_answer,
            'correct_answer': question.answers.filter(is_correct=True).first()
        })
    
    return render(request, 'courses/exam_result_view.html', {
        'exam': exam,
        'result': result,
        'results_published': True,
        'questions_with_answers': questions_with_answers
    })


@login_required
def filter_curriculum_courses(request):
    from django.http import JsonResponse
    from courses.models import CurriculumCourse

    semester_id = request.GET.get('semester_id') or request.GET.get('semester')
    faculty = request.GET.get('faculty')
    department = request.GET.get('department')
    grade = request.GET.get('grade')

    courses = CurriculumCourse.objects.all()
    if semester_id:
        courses = courses.filter(semester_id=semester_id)
    if faculty:
        courses = courses.filter(faculty=faculty)
    if department:
        courses = courses.filter(department=department)
    if grade:
        try:
            grade_int = int(grade)
            courses = courses.filter(grade=grade_int)
        except (ValueError, TypeError):
            pass

    data = [{'id': c.id, 'name': c.name, 'code': c.code or ''} for c in courses]
    return JsonResponse({'courses': data})


def _normalize_header(h):
    """Sütun başlığını normalize et (küçük, boşluksuz, Türkçe/İngilizce eşleme)."""
    if not h:
        return ''
    s = str(h).strip().lower().replace(' ', '_').replace('-', '_')
    aliases = {
        'ders_adı': 'name', 'ders_adi': 'name', 'name': 'name',
        'fakülte': 'faculty', 'fakulte': 'faculty', 'faculty': 'faculty',
        'bölüm': 'department', 'bolum': 'department', 'department': 'department',
        'sınıf': 'grade', 'sinif': 'grade', 'grade': 'grade',
        'akademisyen_email': 'teacher_email', 'teacher_email': 'teacher_email',
        'tarih': 'date', 'date': 'date',
        'saat': 'schedule', 'schedule': 'schedule',
        'gün': 'schedule', 'gun': 'schedule', 'ders_saati': 'schedule',
    }
    return aliases.get(s, s)


def _get_exam_conflict(course, start_date, end_date, exclude_exam_id=None):
    """
    Aynı fakülte/bölüm/sınıf için aynı saat aralığında başka sınav var mı?
    Varsa çakışan Exam döner, yoksa None.
    """
    from courses.models import Exam
    qs = Exam.objects.filter(
        course__allowed_faculty=course.allowed_faculty,
        course__allowed_department=course.allowed_department,
        course__allowed_grade=course.allowed_grade,
    ).filter(
        start_date__lt=end_date,
        end_date__gt=start_date,
    )
    if exclude_exam_id:
        qs = qs.exclude(pk=exclude_exam_id)
    return qs.select_related('course').first()


def _has_schedule_conflict(teacher, course_date, schedule):
    """Aynı akademisyenin aynı gün ve saatte başka dersi var mı? Varsa True döner."""
    if not course_date or not schedule or not str(schedule).strip():
        return False
    import re
    from datetime import time
    time_pattern = r'(\d{1,2})[.:](\d{2})\s*-\s*(\d{1,2})[.:](\d{2})'
    match = re.search(time_pattern, str(schedule).strip())
    if not match:
        return False
    start_hour, start_minute = int(match.group(1)), int(match.group(2))
    end_hour, end_minute = int(match.group(3)), int(match.group(4))
    start_time = time(start_hour, start_minute)
    end_time = time(end_hour, end_minute)
    existing = Course.objects.filter(teacher=teacher, course_date=course_date)
    for existing_course in existing:
        if not existing_course.schedule:
            continue
        em = re.search(time_pattern, existing_course.schedule)
        if not em:
            continue
        es = time(int(em.group(1)), int(em.group(2)))
        ee = time(int(em.group(3)), int(em.group(4)))
        if start_time < ee and end_time > es:
            return True
    return False


def _parse_bulk_date(value):
    """Tarih string veya date/datetime objesini date'e çevir. Excel'den gelen formatlar dahil."""
    if value is None:
        return None
    from datetime import date as date_type
    if isinstance(value, date_type):
        return value
    if isinstance(value, datetime):
        return value.date()
    s = str(value).strip()
    if not s:
        return None
    # Excel bazen "YYYY-MM-DD HH:MM:SS" veya "YYYY-MM-DD 00:00:00" döner
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y', '%d-%m-%Y'):
        try:
            parsed = datetime.strptime(s[:19] if len(s) > 19 else s, fmt)
            return parsed.date()
        except ValueError:
            continue
    # Excel seri tarih (sayı) - openpyxl data_only bazen float verir
    try:
        n = float(s)
        if 1000 < n < 100000:  # makul tarih aralığı
            from datetime import timedelta
            base = datetime(1899, 12, 30).date()
            return base + timedelta(days=int(n))
    except (ValueError, TypeError):
        pass
    return None


def _resolve_faculty_code(value, course_faculty_choices, label_to_code):
    """Fakülte girişini Course.Faculty koduyla eşle (ENG, HLT vb. veya tam ad)."""
    if not value or not str(value).strip():
        return None
    s = str(value).strip()
    codes = [c[0] for c in course_faculty_choices]
    if len(s) <= 4 and s.upper() in codes:
        return s.upper()
    return label_to_code.get(s) or label_to_code.get(s.strip())


def _read_bulk_rows(uploaded_file):
    """Yüklenen dosyadan satırları oku. CSV ve (varsa) Excel destekler."""
    name = (uploaded_file.name or '').lower()
    uploaded_file.seek(0)
    if name.endswith('.csv'):
        import csv
        from io import TextIOWrapper
        try:
            content = TextIOWrapper(uploaded_file, encoding='utf-8-sig', errors='replace')
        except Exception as e:
            logger.debug("_read_bulk_rows utf-8-sig fallback: %s", e)
            uploaded_file.seek(0)
            content = TextIOWrapper(uploaded_file, encoding='utf-8', errors='replace')
        reader = csv.reader(content)
        rows = list(reader)
        return rows
    if name.endswith('.xlsx') or name.endswith('.xls'):
        try:
            import openpyxl
            uploaded_file.seek(0)
            wb = openpyxl.load_workbook(uploaded_file, read_only=True, data_only=True)
            ws = wb.active
            rows = [[str(cell.value) if cell.value is not None else '' for cell in row] for row in ws.iter_rows()]
            wb.close()
            return rows
        except ImportError:
            return None
    return []


@login_required
def bulk_create_courses(request):
    is_admin = request.user.is_superuser or request.user.is_staff
    is_teacher = request.user.role == User.Roles.TEACHER
    if not is_admin and not is_teacher:
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('my_courses')

    from courses.forms import CourseCreateForm as CCF
    course_faculty_choices = list(Course.Faculty.choices)
    faculty_label_to_code = {label: code for code, label in course_faculty_choices}

    if request.method == 'POST':
        form = BulkCourseCreateForm(request.POST, request.FILES)
        default_teacher = None
        if is_teacher:
            default_teacher = request.user
        else:
            if form.is_valid():
                default_teacher = form.cleaned_data.get('default_teacher')
            if not default_teacher and not is_teacher:
                form.add_error('default_teacher', 'Varsayılan akademisyen seçiniz.')

        if form.is_valid():
            semester = form.cleaned_data['semester']
            file_obj = form.cleaned_data['file']
            rows = _read_bulk_rows(file_obj)
            if rows is None:
                form.add_error('file', 'Excel dosyası için openpyxl paketi yüklü değil. CSV kullanın veya: pip install openpyxl')
            elif len(rows) < 2:
                form.add_error('file', 'Dosyada en az bir başlık satırı ve bir veri satırı olmalıdır.')
            else:
                headers = [_normalize_header(c) for c in rows[0]]
                name_col = next((i for i, h in enumerate(headers) if h == 'name'), None)
                faculty_col = next((i for i, h in enumerate(headers) if h == 'faculty'), None)
                dept_col = next((i for i, h in enumerate(headers) if h == 'department'), None)
                grade_col = next((i for i, h in enumerate(headers) if h == 'grade'), None)
                if name_col is None or faculty_col is None or dept_col is None or grade_col is None:
                    form.add_error('file', 'Zorunlu sütunlar: Ders Adı, Fakülte, Bölüm, Sınıf.')
                else:
                    teacher_email_col = next((i for i, h in enumerate(headers) if h == 'teacher_email'), None)
                    date_col = next((i for i, h in enumerate(headers) if h == 'date'), None)
                    schedule_col = next((i for i, h in enumerate(headers) if h == 'schedule'), None)
                    created_count = 0
                    errors = []
                    num_headers = len(rows[0])
                    for row_idx, row in enumerate(rows[1:], start=2):
                        while len(row) < num_headers:
                            row.append('')
                        need = max(name_col, faculty_col, dept_col, grade_col,
                                  teacher_email_col or 0, date_col or 0, schedule_col or 0)
                        while len(row) <= need:
                            row.append('')
                        name_val = (row[name_col] or '').strip()
                        faculty_val = (row[faculty_col] or '').strip()
                        dept_val = (row[dept_col] or '').strip()
                        grade_val = (row[grade_col] or '').strip()
                        if not name_val:
                            errors.append(f'Satır {row_idx}: Ders adı boş.')
                            continue
                        faculty_code = _resolve_faculty_code(faculty_val, course_faculty_choices, faculty_label_to_code)
                        if not faculty_code:
                            errors.append(f'Satır {row_idx}: Geçersiz fakülte "{faculty_val}".')
                            continue
                        if faculty_code not in CCF.FACULTY_TO_DEPARTMENTS:
                            errors.append(f'Satır {row_idx}: Tanımsız fakülte kodu "{faculty_code}".')
                            continue
                        allowed_depts = [d[0] for d in CCF.FACULTY_TO_DEPARTMENTS[faculty_code]]
                        if dept_val not in allowed_depts:
                            errors.append(f'Satır {row_idx}: "{dept_val}" bu fakültede yok. Seçenekler: {", ".join(allowed_depts[:5])}...')
                            continue
                        try:
                            g = int(grade_val) if grade_val else 0
                            max_grade = CCF.FACULTY_MAX_GRADE.get(faculty_code, 4)
                            if g < 1 or g > max_grade:
                                raise ValueError(f'1-{max_grade} olmalı')
                        except (ValueError, TypeError) as e:
                            max_grade = CCF.FACULTY_MAX_GRADE.get(faculty_code, 4)
                            errors.append(f'Satır {row_idx}: Bu fakülte için sınıf 1-{max_grade} olmalı.')
                            continue
                        teacher = default_teacher
                        if is_admin and teacher_email_col is not None and row[teacher_email_col]:
                            email_val = (row[teacher_email_col] or '').strip()
                            if email_val:
                                t = User.objects.filter(email=email_val, role=User.Roles.TEACHER).first()
                                if t:
                                    teacher = t
                                else:
                                    errors.append(f'Satır {row_idx}: Akademisyen bulunamadı "{email_val}".')
                                    continue
                        if not teacher:
                            errors.append(f'Satır {row_idx}: Akademisyen atanamadı.')
                            continue
                        course_date = None
                        if date_col is not None and (row[date_col] if date_col < len(row) else None):
                            course_date = _parse_bulk_date(row[date_col])
                        schedule = ''
                        if schedule_col is not None and schedule_col < len(row):
                            schedule = str(row[schedule_col] or '').strip()
                        if course_date and schedule and _has_schedule_conflict(teacher, course_date, schedule):
                            errors.append(f'Satır {row_idx}: Bu akademisyenin aynı gün ve saatte zaten dersi var (çakışma).')
                            continue
                        curriculum_course = CurriculumCourse.objects.filter(
                            semester=semester, faculty=faculty_code, department=dept_val, grade=g
                        ).filter(Q(name=name_val) | Q(name__icontains=name_val)).first()
                        course = Course(
                            name=name_val,
                            teacher=teacher,
                            semester=semester,
                            curriculum_course=curriculum_course,
                            allowed_faculty=faculty_code,
                            allowed_department=dept_val,
                            allowed_grade=g,
                            schedule=schedule,
                            course_date=course_date,
                        )
                        try:
                            course.save()
                            created_count += 1
                        except Exception as e:
                            logger.warning("bulk_create_courses satır %s kayıt hatası: %s", row_idx, e)
                            errors.append(f'Satır {row_idx}: Kayıt hatası - {e}')
                    if created_count:
                        messages.success(request, f'{created_count} ders oluşturuldu.')
                    if errors:
                        for err in errors[:15]:
                            messages.warning(request, err)
                        if len(errors) > 15:
                            messages.warning(request, f'... ve {len(errors) - 15} ek hata.')
                    if created_count and not errors:
                        if is_admin:
                            return redirect('/yonetim/courses/Course/')
                        return redirect('teacher_panel')
                    if not created_count and errors:
                        pass
        return render(request, 'courses/bulk_course_create.html', {
            'form': form,
            'is_teacher': is_teacher,
            'back_url': 'teacher_panel' if is_teacher else '/yonetim/courses/Course/',
        })
    form = BulkCourseCreateForm()
    if is_teacher:
        form.fields['default_teacher'].required = False
        form.fields['default_teacher'].widget = django_forms.HiddenInput()
        form.initial['default_teacher'] = request.user.pk
    return render(request, 'courses/bulk_course_create.html', {
        'form': form,
        'is_teacher': is_teacher,
        'back_url': 'teacher_panel' if is_teacher else '/yonetim/courses/Course/',
    })


def send_course_notifications(course):
    """
    Ders için uygun öğrencilere bildirim oluşturur (management command tarafından çağrılır).
    Onaylı kayıtlı öğrencilere ders hatırlatması bildirimi gönderir.
    """
    for enrollment in Enrollment.objects.filter(
        course=course, status=Enrollment.Status.APPROVED
    ).select_related('user'):
        Notification.objects.create(
            user=enrollment.user,
            message=f'"{course.name}" dersi ile ilgili hatırlatma.',
            url=f'/kurs/ders-detay/{course.id}/',
        )
