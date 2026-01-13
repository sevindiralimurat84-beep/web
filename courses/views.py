from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Count, Q
from django.http import Http404
from django.utils import timezone
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .models import Course, Enrollment, Notification, Attendance, CourseMaterial
from .forms import CourseCreateForm, CourseMaterialForm
from accounts.models import User, StudentProfile
from django.http import FileResponse, Http404, HttpResponseForbidden
from django.conf import settings
from datetime import datetime, date, time as dt_time, timedelta
import os
import re
import random
import string
import hashlib


@login_required
def my_courses(request):
    # Misafir öğrenci için özel mantık
    if request.user.role == User.Roles.GUEST_STUDENT:
        # Kabul edilmiş dersler - Optimize edilmiş query
        approved_courses = Course.objects.filter(
            enrollments__user=request.user, 
            enrollments__status=Enrollment.Status.APPROVED
        ).select_related('teacher').prefetch_related('enrollments').distinct()
        
        # Filtreleme parametreleri
        faculty_filter = request.GET.get('faculty', '')
        department_filter = request.GET.get('department', '')
        grade_filter = request.GET.get('grade', '')
        date_filter = request.GET.get('date', '')
        time_filter = request.GET.get('time', '')
        teacher_filter = request.GET.get('teacher', '')
        
        # Tüm dersleri filtrele - Optimize edilmiş query
        all_courses = Course.objects.select_related('teacher').prefetch_related('enrollments')
        
        if faculty_filter:
            all_courses = all_courses.filter(allowed_faculty=faculty_filter)
        if department_filter:
            all_courses = all_courses.filter(allowed_department=department_filter)
        if grade_filter:
            try:
                all_courses = all_courses.filter(allowed_grade=int(grade_filter))
            except ValueError:
                pass
        if date_filter:
            try:
                from datetime import datetime
                filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
                all_courses = all_courses.filter(course_date=filter_date)
            except (ValueError, TypeError):
                pass
        if time_filter:
            all_courses = all_courses.filter(schedule__icontains=time_filter)
        if teacher_filter:
            from django.db.models import Q
            all_courses = all_courses.filter(
                Q(teacher__first_name__icontains=teacher_filter) |
                Q(teacher__last_name__icontains=teacher_filter) |
                Q(teacher__email__icontains=teacher_filter)
            )
        
        all_courses = all_courses.order_by('course_date', 'schedule', 'allowed_faculty', 'allowed_department', 'allowed_grade', 'name')
        
        # Her ders için enrollment durumunu kontrol et - Optimize edilmiş
        # Tüm enrollments'ı bir seferde çek
        enrollments_dict = {
            e.course_id: e for e in Enrollment.objects.filter(
                user=request.user, 
                course__in=all_courses
            ).select_related('course')
        }
        
        courses_with_status = []
        for course in all_courses:
            enrollment = enrollments_dict.get(course.id)
            courses_with_status.append({
                'course': course,
                'enrollment_status': enrollment.status if enrollment else None,
                'enrollment_id': enrollment.id if enrollment else None
            })
        
        # Sayfalama
        paginator = Paginator(courses_with_status, 10)
        page = request.GET.get('page', 1)
        try:
            courses_page = paginator.page(page)
        except PageNotAnInteger:
            courses_page = paginator.page(1)
        except EmptyPage:
            courses_page = paginator.page(paginator.num_pages)
        
        # Bölüm ve sınıfa göre grupla (sayfalama için)
        courses_by_department = {}
        for item in courses_page:
            course = item['course']
            key = f"{course.get_allowed_faculty_display()} - {course.allowed_department} - {course.allowed_grade}. Sınıf"
            if key not in courses_by_department:
                courses_by_department[key] = []
            courses_by_department[key].append(item)
        
        # Filtreleme için seçenekler - Tek query ile optimize edilmiş
        all_faculties = Course.objects.values_list('allowed_faculty', flat=True).distinct()
        all_departments = Course.objects.values_list('allowed_department', flat=True).distinct().order_by('allowed_department')
        all_grades = Course.objects.values_list('allowed_grade', flat=True).distinct().order_by('allowed_grade')
        
        # Fakülte seçeneklerini hazırla
        faculty_choices = dict(Course.Faculty.choices)
        faculty_options = [(code, faculty_choices.get(code, code)) for code in all_faculties]
        
        notifications = request.user.notifications.select_related('user').order_by('-created_at')[:10]
        notifications_with_course = []
        # Course ID'leri topla ve tek query ile çek
        course_ids = []
        for notification in notifications:
            if '/ders-detay/' in notification.url:
                try:
                    course_id = int(notification.url.split('/ders-detay/')[1].rstrip('/'))
                    course_ids.append(course_id)
                except (ValueError, IndexError):
                    pass
        
        courses_dict = {c.id: c for c in Course.objects.filter(id__in=course_ids).select_related('teacher')}
        
        for notification in notifications:
            course = None
            if '/ders-detay/' in notification.url:
                try:
                    course_id = int(notification.url.split('/ders-detay/')[1].rstrip('/'))
                    course = courses_dict.get(course_id)
                except (ValueError, IndexError):
                    pass
            elif 'Kod: ' in notification.message:
                try:
                    code = notification.message.split('Kod: ')[1].strip()
                    course = Course.objects.filter(code=code).first()
                except (IndexError, AttributeError):
                    pass
            
            notifications_with_course.append({
                'notification': notification,
                'course': course
            })
        
        return render(request, 'courses/my_courses.html', {
            'approved_courses': approved_courses,
            'courses_by_department': courses_by_department,
            'notifications_with_course': notifications_with_course,
            'is_guest_student': True,
            'courses_page': courses_page,
            'all_faculties': all_faculties,
            'all_departments': all_departments,
            'all_grades': all_grades,
            'faculty_options': faculty_options,
            'faculty_filter': faculty_filter,
            'department_filter': department_filter,
            'grade_filter': grade_filter,
            'date_filter': date_filter,
            'time_filter': time_filter
        })
    
    # Normal öğrenci için tablo formatı ve filtreleme
    # Filtreleme parametreleri
    faculty_filter = request.GET.get('faculty', '')
    department_filter = request.GET.get('department', '')
    grade_filter = request.GET.get('grade', '')
    date_filter = request.GET.get('date', '')
    time_filter = request.GET.get('time', '')
    teacher_filter = request.GET.get('teacher', '')
    
    # Öğrencinin kayıtlı olduğu dersleri filtrele - Optimize edilmiş
    courses = Course.objects.filter(
        enrollments__user=request.user, 
        enrollments__status=Enrollment.Status.APPROVED
    ).select_related('teacher').prefetch_related('enrollments').distinct()
    
    if faculty_filter:
        courses = courses.filter(allowed_faculty=faculty_filter)
    if department_filter:
        courses = courses.filter(allowed_department=department_filter)
    if grade_filter:
        try:
            courses = courses.filter(allowed_grade=int(grade_filter))
        except ValueError:
            pass
    if date_filter:
        try:
            from datetime import datetime
            filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            courses = courses.filter(course_date=filter_date)
        except (ValueError, TypeError):
            pass
    if time_filter:
        courses = courses.filter(schedule__icontains=time_filter)
    if teacher_filter:
        from django.db.models import Q
        courses = courses.filter(
            Q(teacher__first_name__icontains=teacher_filter) |
            Q(teacher__last_name__icontains=teacher_filter) |
            Q(teacher__email__icontains=teacher_filter)
        )
    
    courses = courses.order_by('course_date', 'schedule', 'allowed_faculty', 'allowed_department', 'allowed_grade', 'name')
    
    # Sayfalama
    paginator = Paginator(courses, 10)
    page = request.GET.get('page', 1)
    try:
        courses_page = paginator.page(page)
    except PageNotAnInteger:
        courses_page = paginator.page(1)
    except EmptyPage:
        courses_page = paginator.page(paginator.num_pages)
    
    # Filtreleme için seçenekler
    all_faculties = Course.objects.filter(
        enrollments__user=request.user, 
        enrollments__status=Enrollment.Status.APPROVED
    ).values_list('allowed_faculty', flat=True).distinct()
    all_departments = Course.objects.filter(
        enrollments__user=request.user, 
        enrollments__status=Enrollment.Status.APPROVED
    ).values_list('allowed_department', flat=True).distinct().order_by('allowed_department')
    all_grades = Course.objects.filter(
        enrollments__user=request.user, 
        enrollments__status=Enrollment.Status.APPROVED
    ).values_list('allowed_grade', flat=True).distinct().order_by('allowed_grade')
    
    # Fakülte seçeneklerini hazırla
    faculty_choices = dict(Course.Faculty.choices)
    faculty_options = [(code, faculty_choices.get(code, code)) for code in all_faculties]
    
    notifications = request.user.notifications.select_related('user').order_by('-created_at')[:10]
    
    # Bildirimler için course bilgilerini ekle - Optimize edilmiş
    course_ids = []
    for notification in notifications:
        if '/ders-detay/' in notification.url:
            try:
                course_id = int(notification.url.split('/ders-detay/')[1].rstrip('/'))
                course_ids.append(course_id)
            except (ValueError, IndexError):
                pass
    
    courses_dict = {c.id: c for c in Course.objects.filter(id__in=course_ids).select_related('teacher')}
    
    notifications_with_course = []
    for notification in notifications:
        course = None
        # URL'den course_id çıkar
        if '/ders-detay/' in notification.url:
            try:
                course_id = int(notification.url.split('/ders-detay/')[1].rstrip('/'))
                course = courses_dict.get(course_id)
            except (ValueError, IndexError):
                pass
        # URL yoksa mesajdan kodu çıkar
        elif 'Kod: ' in notification.message:
            try:
                code = notification.message.split('Kod: ')[1].strip()
                course = Course.objects.filter(code=code).first()
            except (IndexError, AttributeError):
                pass
        
        notifications_with_course.append({
            'notification': notification,
            'course': course
        })
    
    return render(request, 'courses/my_courses.html', {
        'courses_page': courses_page,
        'all_faculties': all_faculties,
        'all_departments': all_departments,
        'all_grades': all_grades,
        'faculty_options': faculty_options,
        'faculty_filter': faculty_filter,
        'department_filter': department_filter,
        'grade_filter': grade_filter,
        'date_filter': date_filter,
        'time_filter': time_filter,
        'teacher_filter': teacher_filter,
        'notifications_with_course': notifications_with_course,
        'is_guest_student': False
    })


@login_required
def teacher_panel(request):
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    # Filtreleme parametreleri
    faculty_filter = request.GET.get('faculty', '')
    department_filter = request.GET.get('department', '')
    grade_filter = request.GET.get('grade', '')
    date_filter = request.GET.get('date', '')
    time_filter = request.GET.get('time', '')
    
    # Hocanın derslerini filtrele - Optimize edilmiş
    courses = Course.objects.filter(teacher=request.user).select_related('teacher').prefetch_related('enrollments')
    
    if faculty_filter:
        courses = courses.filter(allowed_faculty=faculty_filter)
    if department_filter:
        courses = courses.filter(allowed_department=department_filter)
    if grade_filter:
        try:
            courses = courses.filter(allowed_grade=int(grade_filter))
        except ValueError:
            pass
    if date_filter:
        try:
            from datetime import datetime
            filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            courses = courses.filter(course_date=filter_date)
        except (ValueError, TypeError):
            pass
    if time_filter:
        courses = courses.filter(schedule__icontains=time_filter)
    
    courses = courses.order_by('course_date', 'schedule', 'allowed_faculty', 'allowed_department', 'allowed_grade', 'name')
    
    # Sayfalama
    paginator = Paginator(courses, 10)
    page = request.GET.get('page', 1)
    try:
        courses_page = paginator.page(page)
    except PageNotAnInteger:
        courses_page = paginator.page(1)
    except EmptyPage:
        courses_page = paginator.page(paginator.num_pages)
    
    # Filtreleme için seçenekler
    all_faculties = Course.objects.filter(teacher=request.user).values_list('allowed_faculty', flat=True).distinct()
    all_departments = Course.objects.filter(teacher=request.user).values_list('allowed_department', flat=True).distinct().order_by('allowed_department')
    all_grades = Course.objects.filter(teacher=request.user).values_list('allowed_grade', flat=True).distinct().order_by('allowed_grade')
    
    # Fakülte seçeneklerini hazırla
    faculty_choices = dict(Course.Faculty.choices)
    faculty_options = [(code, faculty_choices.get(code, code)) for code in all_faculties]
    
    # Bekleyen kayıtları al
    pending_enrollments = Enrollment.objects.filter(
        course__teacher=request.user,
        status=Enrollment.Status.PENDING
    ).select_related('user', 'course').order_by('-created_at')
    
    # Bildirimleri al - Optimize edilmiş
    notifications = request.user.notifications.select_related('user').order_by('-created_at')[:10]
    
    return render(request, 'courses/teacher_panel.html', {
        'courses_page': courses_page,
        'all_faculties': all_faculties,
        'all_departments': all_departments,
        'all_grades': all_grades,
        'faculty_options': faculty_options,
        'faculty_filter': faculty_filter,
        'department_filter': department_filter,
        'grade_filter': grade_filter,
        'date_filter': date_filter,
        'time_filter': time_filter,
        'pending_enrollments': pending_enrollments,
        'notifications': notifications
    })


@login_required
def create_course(request):
    """Ders oluşturma"""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    if request.method == 'POST':
        form = CourseCreateForm(request.POST, request.FILES)
        if form.is_valid():
            course = form.save(commit=False)
            course.teacher = request.user
            # Kod otomatik oluşturulacak (save metodunda)
            course.save()
            
            # Materyalleri kaydet
            material_count = 0
            for key in request.POST.keys():
                if key.startswith('material_title_'):
                    material_count += 1
                    material_num = key.replace('material_title_', '')
                    title = request.POST.get(f'material_title_{material_num}')
                    material_type = request.POST.get(f'material_type_{material_num}')
                    description = request.POST.get(f'material_description_{material_num}', '')
                    file = request.FILES.get(f'material_file_{material_num}')
                    
                    if title and material_type and file:
                        CourseMaterial.objects.create(
                            course=course,
                            title=title,
                            material_type=material_type,
                            file=file,
                            description=description,
                            uploaded_by=request.user
                        )
            
            # Uygun öğrencilere bildirim gönder
            send_course_notifications(course)
            
            if material_count > 0:
                messages.success(request, f'Ders başarıyla oluşturuldu! Ders kodu: {course.code}. {material_count} materyal eklendi.')
            else:
                messages.success(request, f'Ders başarıyla oluşturuldu! Ders kodu: {course.code}')
            return redirect('teacher_panel')
    else:
        form = CourseCreateForm()
    
    return render(request, 'courses/create_course.html', {'form': form})


def send_course_notifications(course):
    """Ders oluşturulduğunda uygun öğrencilere bildirim gönder (sadece normal öğrenciler)"""
    # Normal öğrenci kullanıcıları bul ve kısıtlamalara göre filtrele (misafir öğrenciler hariç)
    students = User.objects.filter(
        role=User.Roles.STUDENT,
        profile__faculty=course.allowed_faculty,
        profile__department=course.allowed_department,
        profile__grade=course.allowed_grade,
        profile__is_completed=True
    )
    
    # Bildirim mesajı oluştur
    date_str = course.course_date.strftime('%d.%m.%Y') if course.course_date else 'Belirtilmemiş'
    schedule_str = course.schedule if course.schedule else 'Belirtilmemiş'
    
    message = (
        f"Yeni ders: {course.name}. "
        f"Tarih: {date_str}, "
        f"Saat: {schedule_str}, "
        f"Kod: {course.code}"
    )
    
    # Her öğrenciye bildirim gönder
    notifications = []
    for student in students:
        notifications.append(
            Notification(
                user=student,
                message=message,
                url=f'/kurs/ders-detay/{course.id}/'
            )
        )
    
    # Toplu oluştur
    if notifications:
        Notification.objects.bulk_create(notifications)


@login_required
def request_enrollment(request, course_id):
    """Misafir öğrenci için katılım talebi gönderme"""
    if request.user.role != User.Roles.GUEST_STUDENT:
        messages.error(request, 'Bu işlem sadece misafir öğrenciler için geçerlidir.')
        return redirect('my_courses')
    
    course = get_object_or_404(Course, id=course_id)
    
    # Zaten enrollment var mı kontrol et
    enrollment, created = Enrollment.objects.get_or_create(
        user=request.user,
        course=course
    )
    
    if created or enrollment.status == Enrollment.Status.REJECTED:
        enrollment.status = Enrollment.Status.PENDING
        enrollment.save()
        Notification.objects.create(
            user=course.teacher,
            message=f"{request.user.get_full_name()} ({request.user.email}) '{course.name}' dersine katılım talebi gönderdi",
            url=f"/admin/courses/enrollment/{enrollment.id}/change/"
        )
        messages.success(request, f'{course.name} dersine katılım talebiniz hocaya iletildi.')
    elif enrollment.status == Enrollment.Status.PENDING:
        messages.info(request, 'Bu ders için zaten bekleyen bir talebiniz var.')
    elif enrollment.status == Enrollment.Status.APPROVED:
        messages.info(request, 'Bu derse zaten kayıtlısınız.')
    
    return redirect('my_courses')


@login_required
def join_by_code(request):
    if request.method == 'POST':
        code = request.POST.get('code', '').upper().strip()
        if not code:
            messages.error(request, 'Lütfen bir ders kodu girin.')
            return redirect('my_courses')
        
        try:
            course = Course.objects.get(code=code)
        except Course.DoesNotExist:
            messages.error(request, 'Geçersiz ders kodu. Lütfen doğru kodu girin.')
            return redirect('my_courses')
        
        # Zaten kayıtlı mı kontrol et
        existing_enrollment = Enrollment.objects.filter(user=request.user, course=course).first()
        
        if existing_enrollment:
            if existing_enrollment.status == Enrollment.Status.APPROVED:
                messages.info(request, 'Bu derse zaten kayıtlısınız.')
            elif existing_enrollment.status == Enrollment.Status.PENDING:
                messages.info(request, 'Bu ders için zaten bekleyen bir talebiniz var.')
            elif existing_enrollment.status == Enrollment.Status.REJECTED:
                # Reddedildiyse tekrar talep gönder
                existing_enrollment.status = Enrollment.Status.PENDING
                existing_enrollment.created_at = timezone.now()
                existing_enrollment.save()
                Notification.objects.create(
                    user=course.teacher, 
                    message=f"{request.user.get_full_name()} ({request.user.email}) '{course.name}' dersine tekrar katılım talebi gönderdi", 
                    url=f"/admin/courses/enrollment/{existing_enrollment.id}/change/"
                )
                messages.success(request, 'Katılım isteğiniz hocaya tekrar iletildi.')
            return redirect('my_courses')
        
        # Yeni kayıt oluştur
        enroll = Enrollment.objects.create(user=request.user, course=course)
        
        if request.user.role == User.Roles.GUEST_STUDENT:
            enroll.status = Enrollment.Status.PENDING
            enroll.save()
            Notification.objects.create(
                user=course.teacher, 
                message=f"{request.user.get_full_name()} ({request.user.email}) '{course.name}' dersine katılım talebi gönderdi", 
                url=f"/admin/courses/enrollment/{enroll.id}/change/"
            )
            messages.success(request, 'Katılım isteğiniz hocaya iletildi. Onay bekliyor.')
        else:
            enroll.status = Enrollment.Status.APPROVED
            enroll.save()
            messages.success(request, f'{course.name} dersine başarıyla katıldınız.')
    
    return redirect('my_courses')


@login_required
def course_detail(request, course_id):
    """Ders detay sayfası"""
    course = get_object_or_404(Course, id=course_id)
    
    # Bildirimi okundu olarak işaretle (URL'e veya mesaja göre)
    if request.user.is_authenticated:
        # Yeni URL formatı
        Notification.objects.filter(
            user=request.user,
            url=f'/kurs/ders-detay/{course_id}/',
            is_read=False
        ).update(is_read=True)
        # Eski bildirimler için mesajdan kontrol et
        Notification.objects.filter(
            user=request.user,
            message__icontains=course.code,
            is_read=False
        ).update(is_read=True)
    
    # Ders zamanının geçip geçmediğini kontrol et
    course_time_passed = is_course_time_passed(course)
    
    # Kısıtlama bilgilerini hazırla
    restrictions = []
    faculty_display = dict(Course.Faculty.choices).get(course.allowed_faculty, course.allowed_faculty)
    restrictions.append(f"Fakülte: {faculty_display}")
    restrictions.append(f"Bölüm: {course.allowed_department}")
    restrictions.append(f"Sınıf: {course.allowed_grade}. Sınıf")
    
    # Materyalleri al (sadece kayıtlı öğrenciler için)
    materials = []
    can_view_materials = False
    
    if request.user.is_authenticated:
        # Hoca ise tüm materyalleri göster
        if request.user.role == User.Roles.TEACHER and course.teacher == request.user:
            materials = CourseMaterial.objects.filter(course=course).order_by('-uploaded_at')
            can_view_materials = True
        # Öğrenci ise kısıtlama kontrolü yap
        elif request.user.role in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
            enrollment = Enrollment.objects.filter(
                user=request.user,
                course=course,
                status=Enrollment.Status.APPROVED
            ).exists()
            
            if enrollment:
                try:
                    profile = request.user.profile
                    if (profile.faculty == course.allowed_faculty and
                        profile.department == course.allowed_department and
                        profile.grade == course.allowed_grade):
                        materials = CourseMaterial.objects.filter(course=course).order_by('-uploaded_at')
                        can_view_materials = True
                except StudentProfile.DoesNotExist:
                    pass
    
    context = {
        'course': course,
        'restrictions': restrictions,
        'materials': materials,
        'can_view_materials': can_view_materials,
        'course_time_passed': course_time_passed,
    }
    return render(request, 'courses/course_detail.html', context)


@login_required
def course_detail_by_code(request, code):
    """Ders detay sayfası (kod ile)"""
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
            message=f"{enroll.course.name} dersine kabul edildiniz", 
            url=f"/kurs/ders-detay/{enroll.course.id}/"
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
def course_attendance(request, course_id):
    """Ders yoklama şeması"""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    
    # Derse kayıtlı onaylanmış öğrencileri al
    enrollments = Enrollment.objects.filter(
        course=course,
        status=Enrollment.Status.APPROVED
    ).select_related('user').order_by('user__first_name', 'user__last_name')
    
    # Tüm yoklama tarihlerini al (benzersiz tarihler)
    attendance_dates = Attendance.objects.filter(
        course=course
    ).values_list('date', flat=True).distinct().order_by('-date')
    
    # Her öğrenci için yoklama durumlarını hazırla
    students_attendance = []
    attendance_dates_list = list(attendance_dates)
    
    for enrollment in enrollments:
        student = enrollment.user
        attendance_records = {}
        
        # Bu öğrencinin tüm yoklama kayıtlarını al
        for date in attendance_dates_list:
            try:
                attendance = Attendance.objects.get(
                    course=course,
                    student=student,
                    date=date
                )
                attendance_records[date] = attendance.status
            except Attendance.DoesNotExist:
                attendance_records[date] = None
        
        # Tarih sırasına göre status listesi oluştur
        status_list = [attendance_records.get(date) for date in attendance_dates_list]
        
        # İstatistikler
        total_attendance = Attendance.objects.filter(
            course=course,
            student=student
        ).count()
        present_count = Attendance.objects.filter(
            course=course,
            student=student,
            status=Attendance.Status.PRESENT
        ).count()
        absent_count = Attendance.objects.filter(
            course=course,
            student=student,
            status=Attendance.Status.ABSENT
        ).count()
        excused_count = Attendance.objects.filter(
            course=course,
            student=student,
            status=Attendance.Status.EXCUSED
        ).count()
        
        attendance_percentage = (present_count / total_attendance * 100) if total_attendance > 0 else 0
        
        students_attendance.append({
            'student': student,
            'status_list': status_list,
            'total_attendance': total_attendance,
            'present_count': present_count,
            'absent_count': absent_count,
            'excused_count': excused_count,
            'attendance_percentage': round(attendance_percentage, 1)
        })
    
    context = {
        'course': course,
        'students_attendance': students_attendance,
        'attendance_dates': attendance_dates_list,
    }
    
    return render(request, 'courses/course_attendance.html', context)


@login_required
def upload_material(request, course_id):
    """Ders materyali yükleme"""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    
    # Zamanı geçen derslerde materyal yüklenemez
    if is_course_time_passed(course):
        messages.error(request, 'Zamanı geçen derslere materyal yüklenemez.')
        return redirect('course_materials', course_id=course_id)
    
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
def course_materials(request, course_id):
    """Ders materyalleri listesi (hoca için)"""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    materials = CourseMaterial.objects.filter(course=course).order_by('-uploaded_at')
    
    return render(request, 'courses/course_materials.html', {
        'course': course,
        'materials': materials
    })


@login_required
def view_material(request, material_id):
    """Ders materyali görüntüleme (kısıtlama kontrolü ile)"""
    material = get_object_or_404(CourseMaterial, id=material_id)
    course = material.course
    
    # Hoca ise direkt erişim
    if request.user.role == User.Roles.TEACHER and course.teacher == request.user:
        return serve_file(material.file)
    
    # Öğrenci ise kısıtlama kontrolü
    if request.user.role in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        # Derse kayıtlı mı kontrol et
        enrollment = Enrollment.objects.filter(
            user=request.user,
            course=course,
            status=Enrollment.Status.APPROVED
        ).exists()
        
        if not enrollment:
            return HttpResponseForbidden('Bu derse kayıtlı değilsiniz.')
        
        # Kısıtlama kontrolü
        try:
            profile = request.user.profile
            if (profile.faculty == course.allowed_faculty and
                profile.department == course.allowed_department and
                profile.grade == course.allowed_grade):
                return serve_file(material.file)
            else:
                return HttpResponseForbidden('Bu materyale erişim yetkiniz yok.')
        except StudentProfile.DoesNotExist:
            return HttpResponseForbidden('Profil bilgileriniz eksik.')
    
    return HttpResponseForbidden('Erişim yetkiniz yok.')


def serve_file(file_field):
    """Dosya servis etme"""
    try:
        if not file_field or not file_field.name:
            raise Http404("Dosya bulunamadı")
        
        file_name = os.path.basename(file_field.name)
        
        # Content type belirleme
        if file_name.lower().endswith('.pdf'):
            content_type = 'application/pdf'
        elif file_name.lower().endswith(('.mp4', '.avi', '.mov', '.mkv', '.webm')):
            content_type = 'video/mp4'  # Genel video type
        else:
            content_type = 'application/octet-stream'
        
        # FileResponse otomatik olarak dosyayı kapatır
        response = FileResponse(file_field.open('rb'), content_type=content_type)
        response['Content-Disposition'] = f'inline; filename="{file_name}"'
        
        # PDF için ek header'lar
        if file_name.lower().endswith('.pdf'):
            response['Content-Type'] = 'application/pdf'
            response['X-Content-Type-Options'] = 'nosniff'
        
        return response
    except FileNotFoundError:
        raise Http404("Dosya bulunamadı")
    except Exception as e:
        raise Http404(f"Dosya yüklenirken hata oluştu: {str(e)}")


@login_required
def delete_material(request, material_id):
    """Ders materyali silme"""
    material = get_object_or_404(CourseMaterial, id=material_id)
    course = material.course
    
    if request.user.role != User.Roles.TEACHER or course.teacher != request.user:
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('my_courses')
    
    # Zamanı geçen derslerde materyal silinemez
    if is_course_time_passed(course):
        messages.error(request, 'Zamanı geçen derslerde materyal silinemez.')
        return redirect('course_materials', course_id=course.id)
    
    if request.method == 'POST':
        material.file.delete(save=False)  # Dosyayı sil
        material.delete()
        messages.success(request, 'Materyal silindi.')
        return redirect('course_materials', course_id=course.id)
    
    return render(request, 'courses/delete_material.html', {
        'material': material,
        'course': course
    })


def create_google_meet_link(course):
    """
    Ders için benzersiz bir Google Meet linki oluştur
    Her ders için aynı link üretilir (deterministic)
    
    NOT: Bu linkler gerçek Google Meet toplantıları değildir.
    Gerçek toplantılar için Google Calendar API kullanılmalıdır.
    """
    from .google_meet_helper import generate_meet_code_from_course
    return generate_meet_code_from_course(course)


def generate_unique_meet_code(course):
    """
    Ders için benzersiz bir Google Meet kodu oluştur
    Ders kodunu ve ID'yi kullanarak benzersiz bir kod oluşturur
    Her ders için aynı kod üretilir (deterministic)
    """
    # Ders kodunu ve ID'yi kullanarak benzersiz bir kod oluştur
    unique_string = f"{course.code}-{course.id}-{course.teacher.id}"
    hash_object = hashlib.md5(unique_string.encode())
    hash_hex = hash_object.hexdigest()[:10]  # İlk 10 karakteri al
    
    # Google Meet formatına uygun hale getir: 3-4-3 format
    # Hash'ten alınan karakterleri küçük harf ve rakamlara çevir
    chars = string.ascii_lowercase + string.digits
    
    def convert_to_meet_char(c):
        """Karakteri Google Meet formatına uygun karaktere çevir"""
        if c.isdigit():
            return c
        # Harf ise, hash değerine göre bir karakter seç
        idx = ord(c) % len(chars)
        return chars[idx]
    
    part1 = ''.join(convert_to_meet_char(c) for c in hash_hex[:3])
    part2 = ''.join(convert_to_meet_char(c) for c in hash_hex[3:7])
    part3 = ''.join(convert_to_meet_char(c) for c in hash_hex[7:10])
    
    meet_code = f"{part1}-{part2}-{part3}"
    return f"https://meet.google.com/{meet_code}"


def generate_google_meet_link():
    """Eski fonksiyon - geriye dönük uyumluluk için"""
    import string
    import random
    
    # Google Meet link formatı: 3 harf-4 harf-3 harf
    chars = string.ascii_lowercase + string.digits
    
    part1 = ''.join(random.choice(chars) for _ in range(3))
    part2 = ''.join(random.choice(chars) for _ in range(4))
    part3 = ''.join(random.choice(chars) for _ in range(3))
    
    meet_code = f"{part1}-{part2}-{part3}"
    return f"https://meet.google.com/{meet_code}"


def parse_schedule_time(schedule_str):
    """Ders saatini parse et (örn: '14:00-16:00' veya '14:00')"""
    if not schedule_str:
        return None
    
    # Saat aralığı formatı: "14:00-16:00"
    time_range_match = re.match(r'(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})', schedule_str)
    if time_range_match:
        hour = int(time_range_match.group(1))
        minute = int(time_range_match.group(2))
        return dt_time(hour, minute)
    
    # Tek saat formatı: "14:00"
    time_match = re.match(r'(\d{1,2}):(\d{2})', schedule_str)
    if time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2))
        return dt_time(hour, minute)
    
    return None


def is_course_time_passed(course):
    """Dersin zamanının geçip geçmediğini kontrol et"""
    if not course.course_date:
        return False
    
    today = date.today()
    course_date = course.course_date
    
    # Tarih geçmişse
    if course_date < today:
        return True
    
    # Bugünse saat kontrolü yap
    if course_date == today:
        course_time = parse_schedule_time(course.schedule)
        if course_time:
            now = datetime.now().time()
            if now > course_time:
                return True
    
    return False


def is_course_time_reached(course):
    """Dersin zamanının gelip gelmediğini kontrol et"""
    # Eğer tarih ve saat belirtilmemişse, ders başlatılabilir
    if not course.course_date:
        return True  # Tarih yoksa başlatılabilir
    
    today = date.today()
    course_date = course.course_date
    
    # Tarih gelecekteyse
    if course_date > today:
        return False
    
    # Bugünse saat kontrolü yap
    if course_date == today:
        course_time = parse_schedule_time(course.schedule)
        if course_time:
            now = datetime.now().time()
            # Ders saati gelmişse (5 dakika tolerans)
            from datetime import timedelta
            tolerance = timedelta(minutes=5)
            course_datetime = datetime.combine(today, course_time)
            now_datetime = datetime.now()
            if now_datetime < course_datetime - tolerance:
                return False
        # Saat belirtilmemişse başlatılabilir
        else:
            return True
    
    # Tarih bugün veya geçmişse ve saat kontrolü geçtiyse
    return True


@login_required
def start_course(request, course_id):
    """Dersi başlat"""
    if request.user.role != User.Roles.TEACHER:
        messages.error(request, 'Bu işlem sadece hocalar için geçerlidir.')
        return redirect('my_courses')
    
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    
    # Ders zamanı geçmişse başlatılamaz
    if is_course_time_passed(course):
        messages.error(request, 'Zamanı geçen dersler başlatılamaz.')
        return redirect('teacher_panel')
    
    # Ders zamanı gelmemişse başlatılamaz (sadece tarih ve saat belirtilmişse kontrol et)
    # Eğer tarih veya saat yoksa, ders başlatılabilir
    if course.course_date and course.schedule:
        if not is_course_time_reached(course):
            messages.error(request, f'Ders başlatılamaz: Ders zamanı henüz gelmedi. (Tarih: {course.course_date.strftime("%d.%m.%Y")}, Saat: {course.schedule})')
            return redirect('teacher_panel')
    
    try:
        # Google Meet linki oluştur (eğer yoksa veya boşsa)
        if not course.meet_link or (isinstance(course.meet_link, str) and course.meet_link.strip() == ''):
            # Google Calendar API ile gerçek toplantı oluşturmayı dene
            from .google_meet_helper import create_google_meet_via_calendar
            try:
                meet_link = create_google_meet_via_calendar(course, teacher_email=request.user.email)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(f'Google Calendar API kullanılamadı, basit link oluşturuluyor: {str(e)}')
                meet_link = create_google_meet_link(course)
            
            course.meet_link = meet_link
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f'Google Meet linki oluşturuldu: {meet_link} for course {course.id}')
        
        # Dersi başlat
        course.is_live = True
        course.save(update_fields=['is_live', 'meet_link'])  # Sadece gerekli alanları güncelle
        
        # Veritabanından tekrar yükle ve kontrol et
        course.refresh_from_db()
        
        # Meet linkinin oluşturulduğunu kontrol et
        if not course.meet_link or (isinstance(course.meet_link, str) and course.meet_link.strip() == ''):
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f'Google Meet linki kaydedilemedi. Course ID: {course.id}')
            messages.error(request, 'Google Meet linki oluşturulamadı. Lütfen tekrar deneyin.')
            return redirect('teacher_panel')
        
        # Hocayı Google Meet'e yönlendir (kurucu olarak)
        # Not: Bu link gerçek bir toplantı değil, kullanıcılar Google Meet'te yeni toplantı başlatmalı
        # Gelecekte Google Calendar API ile gerçek toplantı oluşturulabilir
        from django.http import HttpResponseRedirect
        messages.success(request, f'{course.name} dersi başlatıldı. Google Meet toplantısına yönlendiriliyorsunuz...')
        # Google Meet linkine yönlendir (kullanıcılar orada yeni toplantı başlatabilir)
        return HttpResponseRedirect(course.meet_link)
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f'Ders başlatma hatası: {str(e)}', exc_info=True)
        messages.error(request, f'Ders başlatılırken bir hata oluştu: {str(e)}')
        return redirect('teacher_panel')
