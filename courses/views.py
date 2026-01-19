from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Count, Q
from django.http import Http404
from django.utils import timezone
from .models import Course, Enrollment, Notification, Attendance, CourseMaterial
from .forms import CourseCreateForm, CourseMaterialForm
from accounts.models import User, StudentProfile
from django.http import FileResponse, Http404, HttpResponseForbidden
import os


@login_required
def my_courses(request):
    from django.core.paginator import Paginator
    from django.db.models import Case, When, Value, IntegerField
    from django.utils import timezone
    from courses.templatetags.date_filters import is_course_time_passed
    
    # Filtreleme parametreleri
    faculty_filter = request.GET.get('faculty', '')
    department_filter = request.GET.get('department', '')
    grade_filter = request.GET.get('grade', '')
    date_filter = request.GET.get('date', '')
    time_filter = request.GET.get('time', '')
    
    today = timezone.now().date()
    
    # Misafir öğrenci için özel görünüm
    is_guest_student = request.user.role == User.Roles.GUEST_STUDENT
    
    # Kabul edildiğim dersler (sadece APPROVED enrollments)
    approved_courses = Course.objects.filter(
        enrollments__user=request.user, 
        enrollments__status=Enrollment.Status.APPROVED
    ).distinct().select_related('teacher')
    
    # Filtreleme uygula (kabul edildiğim dersler için)
    if faculty_filter:
        approved_courses = approved_courses.filter(allowed_faculty=faculty_filter)
    if department_filter:
        approved_courses = approved_courses.filter(allowed_department=department_filter)
    if grade_filter:
        approved_courses = approved_courses.filter(allowed_grade=int(grade_filter))
    if date_filter:
        approved_courses = approved_courses.filter(course_date=date_filter)
    if time_filter:
        approved_courses = approved_courses.filter(schedule__icontains=time_filter)
    
    # Misafir öğrenci için tüm dersler (kayıtlı olmayanlar dahil)
    all_available_courses = None
    all_available_courses_page = None
    if is_guest_student:
        # Tüm dersleri al (kayıtlı olmayanlar dahil)
        all_available_courses = Course.objects.all().select_related('teacher')
        
        # Zamanı geçen veya bitirilen dersleri hariç tut
        # Önce bitirilen dersleri hariç tut
        all_available_courses = all_available_courses.exclude(is_finished=True)
        
        # Python tarafında zamanı geçen dersleri filtrele
        courses_list_all = list(all_available_courses)
        filtered_courses = []
        for course in courses_list_all:
            # Zamanı geçmemiş ve bitirilmemiş dersleri ekle
            if not course.is_finished and not is_course_time_passed(course):
                filtered_courses.append(course)
        
        # Filtreleme uygula (tüm dersler için)
        if faculty_filter:
            filtered_courses = [c for c in filtered_courses if c.allowed_faculty == faculty_filter]
        if department_filter:
            filtered_courses = [c for c in filtered_courses if c.allowed_department == department_filter]
        if grade_filter:
            filtered_courses = [c for c in filtered_courses if c.allowed_grade == int(grade_filter)]
        if date_filter:
            filtered_courses = [c for c in filtered_courses if c.course_date and c.course_date.strftime('%Y-%m-%d') == date_filter]
        if time_filter:
            filtered_courses = [c for c in filtered_courses if c.schedule and time_filter in c.schedule]
        
        # Kullanıcının zaten APPROVED kayıtlı olduğu dersleri hariç tut (PENDING olanlar gösterilecek)
        approved_enrolled_course_ids = Enrollment.objects.filter(
            user=request.user,
            status=Enrollment.Status.APPROVED
        ).values_list('course_id', flat=True)
        filtered_courses = [c for c in filtered_courses if c.id not in approved_enrolled_course_ids]
        
        # PENDING durumundaki enrollments'ları al (onay bekliyor bildirimi için)
        pending_enrollments = Enrollment.objects.filter(
            user=request.user,
            status=Enrollment.Status.PENDING
        ).select_related('course')
        pending_course_ids = {e.course_id: e for e in pending_enrollments}
        
        # Sıralama - tarihe göre (yeni tarihler önce)
        filtered_courses.sort(key=lambda x: (
            x.course_date if x.course_date else timezone.now().date(),
            x.name
        ), reverse=True)
        
        # Sayfalama - her sayfada 10 ders
        paginator_all = Paginator(filtered_courses, 10)
        page_number_all = request.GET.get('page_all', 1)
        all_available_courses_page = paginator_all.get_page(page_number_all)
    
    # Normal öğrenci için eski mantık
    all_courses = approved_courses
    
    # Sıralama için annotate ekle - zamanı geçen/bitirilen dersler alta
    # İç içe Case kullanımı SQLite'da sorun yaratıyor, bu yüzden basitleştiriyoruz
    courses = approved_courses.annotate(
        sort_order=Case(
            # Bitirilen dersler en alta (3)
            When(is_finished=True, then=Value(3)),
            # Geçmiş tarihli dersler (2)
            When(course_date__lt=today, then=Value(2)),
            # Gelecek dersler önce (0)
            When(course_date__gte=today, then=Value(0)),
            # Tarihi olmayan dersler (1)
            When(course_date__isnull=True, then=Value(1)),
            default=Value(1),
            output_field=IntegerField(),
        )
    )
    
    # Önce sort_order'a göre, sonra course_date'e göre, sonra name'e göre sırala
    courses = courses.order_by('sort_order', 'course_date', 'name')
    
    # Python tarafında zamanı geçen dersleri kontrol et ve sıralamayı düzelt
    # (is_course_time_passed hem tarih hem saat kontrolü yapıyor)
    courses_list = list(courses)
    courses_to_move = []
    courses_to_keep = []
    
    for course in courses_list:
        # Bitirilmiş veya zamanı geçen dersleri ayır
        if course.is_finished or is_course_time_passed(course):
            courses_to_move.append(course)
        else:
            courses_to_keep.append(course)
    
    # Önce normal dersler, sonra bitirilen/zamanı geçen dersler
    courses = courses_to_keep + courses_to_move
    
    # Sayfalama - her sayfada 10 ders
    paginator = Paginator(courses, 10)
    page_number = request.GET.get('page', 1)
    courses_page = paginator.get_page(page_number)
    
    # Filtreleme seçenekleri
    faculty_options = Course.Faculty.choices
    
    # Misafir öğrenci için tüm derslerden filtreleme seçenekleri, normal öğrenci için kayıtlı olduğu derslerden
    if is_guest_student:
        all_departments = Course.objects.all().values_list('allowed_department', flat=True).distinct().order_by('allowed_department')
        all_grades = Course.objects.all().values_list('allowed_grade', flat=True).distinct().order_by('allowed_grade')
    else:
        all_departments = Course.objects.filter(
            enrollments__user=request.user,
            enrollments__status=Enrollment.Status.APPROVED
        ).values_list('allowed_department', flat=True).distinct().order_by('allowed_department')
        all_grades = Course.objects.filter(
            enrollments__user=request.user,
            enrollments__status=Enrollment.Status.APPROVED
        ).values_list('allowed_grade', flat=True).distinct().order_by('allowed_grade')
    
    notifications = request.user.notifications.order_by('-created_at')[:10]
    
    # Bildirimler için course bilgilerini ekle
    notifications_with_course = []
    for notification in notifications:
        course = None
        # URL'den course_id çıkar
        if '/ders-detay/' in notification.url:
            try:
                course_id = int(notification.url.split('/ders-detay/')[1].rstrip('/'))
                course = Course.objects.filter(id=course_id).first()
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
        'notifications_with_course': notifications_with_course,
        'faculty_options': faculty_options,
        'all_departments': all_departments,
        'all_grades': all_grades,
        'faculty_filter': faculty_filter,
        'department_filter': department_filter,
        'grade_filter': grade_filter,
        'date_filter': date_filter,
        'time_filter': time_filter,
        'is_guest_student': is_guest_student,
        'all_available_courses_page': all_available_courses_page,
        'pending_course_ids': pending_course_ids if is_guest_student else {},
    })


@login_required
def teacher_panel(request):
    from django.core.paginator import Paginator
    
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    # Filtreleme parametreleri
    faculty_filter = request.GET.get('faculty', '')
    department_filter = request.GET.get('department', '')
    grade_filter = request.GET.get('grade', '')
    date_filter = request.GET.get('date', '')
    time_filter = request.GET.get('time', '')
    
    # Dersleri filtrele - bitirilen ve zamanı geçen dersler en alta
    from django.db.models import Case, When, Value, IntegerField
    from django.utils import timezone
    from courses.templatetags.date_filters import is_course_time_passed
    
    today = timezone.now().date()
    
    courses = Course.objects.filter(teacher=request.user).select_related('semester', 'curriculum_course').prefetch_related('enrollments')
    
    if faculty_filter:
        courses = courses.filter(allowed_faculty=faculty_filter)
    if department_filter:
        courses = courses.filter(allowed_department=department_filter)
    if grade_filter:
        courses = courses.filter(allowed_grade=int(grade_filter))
    if date_filter:
        courses = courses.filter(course_date=date_filter)
    if time_filter:
        courses = courses.filter(schedule__icontains=time_filter)
    
    # QuerySet'i listeye çevir (prefetch için)
    courses_list = list(courses)
    
    # Öğrenci sayılarını hesapla ve sıralama için ayır
    courses_with_stats = []
    courses_to_move = []  # Bitirilen/zamanı geçen dersler
    
    for course in courses_list:
        # Prefetch edilmiş enrollments'ları kullan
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
        
        # Bitirilmiş veya zamanı geçen dersleri ayır
        if course.is_finished or is_course_time_passed(course):
            courses_to_move.append(course_data)
        else:
            courses_with_stats.append(course_data)
    
    # Normal dersleri tarih sırasına göre sırala (önce geçmiş, sonra gelecek)
    courses_with_stats.sort(key=lambda x: (
        0 if x['course'].course_date and x['course'].course_date < today else 1 if x['course'].course_date else 2,
        x['course'].course_date or timezone.now().date(),
        x['course'].name
    ))
    
    # Bitirilen/zamanı geçen dersleri de tarih sırasına göre sırala
    courses_to_move.sort(key=lambda x: (
        x['course'].course_date or timezone.now().date(),
        x['course'].name
    ))
    
    # Önce normal dersler, sonra bitirilen/zamanı geçen dersler
    courses_with_stats = courses_with_stats + courses_to_move
    
    # Sayfalama - her sayfada 10 ders
    paginator = Paginator(courses_with_stats, 10)
    page_number = request.GET.get('page', 1)
    courses_page = paginator.get_page(page_number)
    
    # Filtreleme seçenekleri
    faculty_options = Course.Faculty.choices
    all_departments = Course.objects.filter(teacher=request.user).values_list('allowed_department', flat=True).distinct().order_by('allowed_department')
    all_grades = Course.objects.filter(teacher=request.user).values_list('allowed_grade', flat=True).distinct().order_by('allowed_grade')
    
    # Katılma talepleri (PENDING enrollments)
    pending_enrollments = Enrollment.objects.filter(
        course__teacher=request.user,
        status=Enrollment.Status.PENDING
    ).select_related('course', 'user').order_by('-created_at')
    
    # Sayfalama - her sayfada 15 talep
    paginator_enrollments = Paginator(pending_enrollments, 15)
    page_number_enrollments = request.GET.get('page_enrollments', 1)
    enrollments_page = paginator_enrollments.get_page(page_number_enrollments)
    
    return render(request, 'courses/teacher_panel.html', {
        'courses_page': courses_page,
        'faculty_options': faculty_options,
        'all_departments': all_departments,
        'all_grades': all_grades,
        'faculty_filter': faculty_filter,
        'department_filter': department_filter,
        'grade_filter': grade_filter,
        'date_filter': date_filter,
        'time_filter': time_filter,
        'enrollments_page': enrollments_page,
    })


@login_required
def create_course(request):
    """Ders oluşturma"""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    if request.method == 'POST':
        form = CourseCreateForm(request.POST, request.FILES)
        # Teacher bilgisini form'a ekle (clean metodunda kullanılacak)
        form.teacher = request.user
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
            
            # Bildirim signal ile otomatik gönderilecek (signals.py'de auto_enroll_students_to_course)
            
            if material_count > 0:
                messages.success(request, f'Ders başarıyla oluşturuldu! Ders kodu: {course.code}. {material_count} materyal eklendi.')
            else:
                messages.success(request, f'Ders başarıyla oluşturuldu! Ders kodu: {course.code}')
            return redirect('teacher_panel')
    else:
        form = CourseCreateForm()
    
    return render(request, 'courses/create_course.html', {'form': form})


# send_course_notifications fonksiyonu kaldırıldı - Signal ile otomatik bildirim gönderiliyor (signals.py'de auto_enroll_students_to_course)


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
            # Misafir öğrenci ise her zaman onay beklemeli
            if request.user.role == User.Roles.GUEST_STUDENT:
                enroll.status = Enrollment.Status.PENDING
                enroll.save()
                Notification.objects.create(
                    user=course.teacher, 
                    message=f"{request.user.get_full_name()} dersi için katılım isteği gönderdi: {course.name}", 
                    url=f'/kurs/akademisyen/panel/#enrollment-requests'
                )
                messages.info(request, 'Katılım isteğiniz hocaya iletildi.')
            # Normal öğrenci ise bölüm ve sınıf kontrolü yap
            elif request.user.role == User.Roles.STUDENT:
                try:
                    profile = request.user.profile
                    # Öğrencinin bölümü ve sınıfı dersin bölümü ve sınıfıyla eşleşiyorsa otomatik onay
                    if (profile.faculty == course.allowed_faculty and
                        profile.department == course.allowed_department and
                        profile.grade == course.allowed_grade):
                        enroll.status = Enrollment.Status.APPROVED
                        enroll.save()
                        messages.success(request, 'Derse eklendiniz.')
                    else:
                        # Bölüm/sınıf eşleşmiyorsa onay beklemeli
                        enroll.status = Enrollment.Status.PENDING
                        enroll.save()
                        Notification.objects.create(
                            user=course.teacher, 
                            message=f"{request.user.get_full_name()} dersi için katılım isteği gönderdi: {course.name} (Bölüm: {profile.department}, Sınıf: {profile.grade})", 
                            url=f'/kurs/akademisyen/panel/#enrollment-requests'
                        )
                        messages.info(request, 'Katılım isteğiniz hocaya iletildi. Onay bekleniyor.')
                except StudentProfile.DoesNotExist:
                    # Profil yoksa onay beklemeli
                    enroll.status = Enrollment.Status.PENDING
                    enroll.save()
                    Notification.objects.create(
                        user=course.teacher, 
                        message=f"{request.user.get_full_name()} dersi için katılım isteği gönderdi: {course.name}", 
                        url=f'/kurs/akademisyen/panel/#enrollment-requests'
                    )
                    messages.info(request, 'Katılım isteğiniz hocaya iletildi. Profil bilgilerinizi tamamlamanız gerekiyor.')
            else:
                # Diğer roller için onay beklemeli
                enroll.status = Enrollment.Status.PENDING
                enroll.save()
                Notification.objects.create(
                    user=course.teacher, 
                    message=f"{request.user.get_full_name()} dersi için katılım isteği gönderdi: {course.name}", 
                    url=f'/kurs/akademisyen/panel/#enrollment-requests'
                )
                messages.info(request, 'Katılım isteğiniz hocaya iletildi.')
        else:
            # Zaten kayıt var
            if enroll.status == Enrollment.Status.APPROVED:
                messages.info(request, 'Bu derse zaten kayıtlısınız.')
            elif enroll.status == Enrollment.Status.PENDING:
                messages.info(request, 'Kayıt talebiniz bekliyor.')
            else:
                # Reddedilmişse yeni talep oluştur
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
        # Signal ile yoklama kaydı otomatik oluşturulacak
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
def course_attendance(request, course_id):
    """Ders yoklama şeması"""
    from courses.templatetags.date_filters import is_course_time_passed
    
    course = get_object_or_404(Course, id=course_id)
    
    # Öğretmen kontrolü
    is_teacher = request.user.role == User.Roles.TEACHER and course.teacher == request.user
    
    # Öğrenci kontrolü - sadece zamanı geçen derslerde yoklama görebilir
    is_student = request.user.role in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]
    can_student_view = False
    
    if is_student:
        # Derse kayıtlı mı kontrol et
        enrollment = Enrollment.objects.filter(
            user=request.user,
            course=course,
            status=Enrollment.Status.APPROVED
        ).exists()
        
        if enrollment:
            # Zamanı geçen derslerde yoklama görebilir
            if is_course_time_passed(course) or course.is_finished:
                can_student_view = True
    
    if not is_teacher and not can_student_view:
        messages.error(request, 'Bu sayfaya erişim yetkiniz yok.')
        return redirect('my_courses')
    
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
        # İzinli mantığı kaldırıldı - sadece geldi/gelmedi
        attendance_percentage = (present_count / total_attendance * 100) if total_attendance > 0 else 0
        
        students_attendance.append({
            'student': student,
            'status_list': status_list,
            'total_attendance': total_attendance,
            'present_count': present_count,
            'absent_count': absent_count,
            'attendance_percentage': round(attendance_percentage, 1)
        })
    
    # Öğrenci için sadece kendi yoklamasını göster
    student_attendance = None
    student_stats = None
    if is_student and can_student_view:
        student_attendance = Attendance.objects.filter(
            course=course,
            student=request.user
        ).order_by('-date')
        
        # Öğrenci istatistikleri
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
    }
    
    return render(request, 'courses/course_attendance.html', context)


@login_required
def upload_material(request, course_id):
    """Ders materyali yükleme"""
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
        file_path = file_field.path
        file_name = os.path.basename(file_field.name)
        
        # Content type belirleme
        if file_name.lower().endswith('.pdf'):
            content_type = 'application/pdf'
        elif file_name.lower().endswith(('.mp4', '.avi', '.mov', '.mkv', '.webm')):
            content_type = 'video/mp4'  # Genel video type
        else:
            content_type = 'application/octet-stream'
        
        response = FileResponse(open(file_path, 'rb'), content_type=content_type)
        response['Content-Disposition'] = f'inline; filename="{file_name}"'
        return response
    except Exception as e:
        raise Http404(f"Dosya bulunamadı: {str(e)}")


@login_required
def delete_material(request, material_id):
    """Ders materyali silme"""
    material = get_object_or_404(CourseMaterial, id=material_id)
    course = material.course
    
    if request.user.role != User.Roles.TEACHER or course.teacher != request.user:
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('my_courses')
    
    if request.method == 'POST':
        material.file.delete(save=False)  # Dosyayı sil
        material.delete()
        messages.success(request, 'Materyal silindi.')
        return redirect('course_materials', course_id=course.id)
    
    return render(request, 'courses/delete_material.html', {
        'material': material,
        'course': course
    })


@login_required
def mark_notification_read(request, notification_id):
    """Bildirimi okundu olarak işaretle"""
    from django.http import JsonResponse
    from .models import Notification
    from django.template.loader import render_to_string
    
    try:
        notification = Notification.objects.get(id=notification_id, user=request.user)
        notification.is_read = True
        notification.save()
        
        # Güncel bildirim listesini al
        notifications = request.user.notifications.order_by('-created_at')[:10]
        unread_count = request.user.notifications.filter(is_read=False).count()
        
        # Bildirim listesi HTML'ini oluştur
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
    """Bildirimi sil"""
    from django.http import JsonResponse
    from .models import Notification
    from django.template.loader import render_to_string
    
    try:
        notification = Notification.objects.get(id=notification_id, user=request.user)
        notification.delete()
        
        # Güncel bildirim listesini al
        notifications = request.user.notifications.order_by('-created_at')[:10]
        unread_count = request.user.notifications.filter(is_read=False).count()
        
        # Bildirim listesi HTML'ini oluştur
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
    """Bildirimleri JSON olarak döndür (otomatik yenileme için)"""
    from django.http import JsonResponse
    from .models import Notification
    from django.template.loader import render_to_string
    
    notifications = request.user.notifications.order_by('-created_at')[:10]
    unread_count = request.user.notifications.filter(is_read=False).count()
    
    # Bildirim listesi HTML'ini oluştur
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
    """Ders kayıt talebi"""
    course = get_object_or_404(Course, id=course_id)
    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        messages.error(request, 'Sadece öğrenciler ders kaydı yapabilir.')
        return redirect('my_courses')
    
    # Zaten kayıtlı mı kontrol et
    existing = Enrollment.objects.filter(user=request.user, course=course).first()
    enrollment_created = False
    
    if existing:
        if existing.status == Enrollment.Status.APPROVED:
            messages.info(request, 'Bu derse zaten kayıtlısınız.')
        elif existing.status == Enrollment.Status.PENDING:
            messages.info(request, 'Kayıt talebiniz bekliyor.')
        else:
            # Reddedilmişse yeni talep oluştur
            existing.status = Enrollment.Status.PENDING
            existing.save()
            enrollment_created = True
            messages.success(request, 'Kayıt talebiniz gönderildi.')
    else:
        Enrollment.objects.create(user=request.user, course=course, status=Enrollment.Status.PENDING)
        enrollment_created = True
        messages.success(request, 'Kayıt talebiniz gönderildi.')
    
    # Akademisyene bildirim gönder
    if enrollment_created:
        Notification.objects.create(
            user=course.teacher,
            message=f"{request.user.get_full_name() or request.user.email} dersinize katılım talebi gönderdi: {course.name}",
            url=f"/kurs/akademisyen/panel/#enrollment-requests"
        )
    
    return redirect('course_detail', course_id=course.id)


@login_required
def join_meet_and_mark_attendance(request, course_id):
    """Google Meet'e katıl ve yoklama işaretle"""
    from courses.templatetags.date_filters import is_course_time_passed
    
    course = get_object_or_404(Course, id=course_id)
    
    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        messages.error(request, 'Sadece öğrenciler derse katılabilir.')
        return redirect('my_courses')
    
    # Zamanı geçen derslere katılınamaz
    if is_course_time_passed(course):
        messages.error(request, 'Zamanı geçen derslere katılınamaz.')
        return redirect('my_courses')
    
    # Kayıt kontrolü
    enrollment = Enrollment.objects.filter(
        user=request.user,
        course=course,
        status=Enrollment.Status.APPROVED
    ).exists()
    
    if not enrollment:
        messages.error(request, 'Bu derse kayıtlı değilsiniz.')
        return redirect('my_courses')
    
    # Google Meet'e katılanların mailinden yoklama işaretle
    # Kullanıcı bu fonksiyona geldiğinde Google Meet'e katılmış sayılır
    if course.course_date:
        Attendance.objects.update_or_create(
            course=course,
            student=request.user,
            date=course.course_date,
            defaults={'status': Attendance.Status.PRESENT}
        )
    
    if course.meet_link:
        return redirect(course.meet_link)
    else:
        messages.error(request, 'Ders linki bulunamadı.')
        return redirect('course_detail', course_id=course.id)


@login_required
def start_course(request, course_id):
    """Dersi başlat"""
    from courses.templatetags.date_filters import is_course_time_passed
    
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    
    if request.user.role != User.Roles.TEACHER:
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('my_courses')
    
    # Zamanı geçen dersler başlatılamaz
    if is_course_time_passed(course):
        messages.error(request, 'Zamanı geçen dersler başlatılamaz.')
        return redirect('teacher_panel')
    
    # Google Meet linki oluştur
    if not course.meet_link:
        try:
            from .google_calendar_api import create_google_meet_link, create_deterministic_meet_link
            
            # Önce gerçek Google Meet linki oluşturmayı dene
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
                # API başarısız olursa deterministik link oluştur
                course.meet_link = create_deterministic_meet_link(course.name)
                messages.success(request, 'Ders başlatıldı. (Google Meet API kullanılamadı, placeholder link oluşturuldu)')
        except Exception as e:
            # Hata durumunda deterministik link oluştur
            try:
                from .google_calendar_api import create_deterministic_meet_link
                course.meet_link = create_deterministic_meet_link(course.name)
                messages.warning(request, f'Ders başlatıldı ancak Google Meet linki oluşturulurken hata oluştu: {str(e)}')
            except:
                # En son çare olarak basit link
                import random
                import string
                code = ''.join(random.choices(string.ascii_lowercase, k=10))
                course.meet_link = f"https://meet.google.com/{code[:3]}-{code[3:7]}-{code[7:10]}"
                messages.warning(request, 'Ders başlatıldı ancak Google Meet linki oluşturulamadı.')
    
    course.is_live = True
    course.save()
    
    if not messages.get_messages(request):
        messages.success(request, 'Ders başlatıldı.')
    
    return redirect('teacher_panel')


@login_required
def stop_course(request, course_id):
    """Dersi bitir"""
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    
    if request.user.role != User.Roles.TEACHER:
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('my_courses')
    
    # Sadece başlatılmış dersler bitirilebilir
    if not course.is_live:
        messages.error(request, 'Sadece başlatılmış dersler bitirilebilir.')
        return redirect('teacher_panel')
    
    course.is_live = False
    course.is_finished = True
    course.save()
    messages.success(request, 'Ders başarıyla bitirildi.')
    
    return redirect('teacher_panel')


@login_required
def exam_list(request):
    """Akademisyen sınav listesi"""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    from .models import Exam
    exams = Exam.objects.filter(created_by=request.user).select_related('course').order_by('-created_at')
    
    exams_with_stats = []
    for exam in exams:
        exams_with_stats.append({
            'exam': exam,
            'participants_count': exam.get_total_participants(),
            'average_score': exam.get_average_score(),
        })
    
    return render(request, 'courses/exam_list.html', {
        'exams_with_stats': exams_with_stats
    })


@login_required
def create_exam(request):
    """Sınav oluştur"""
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    from .models import Exam
    from django.http import JsonResponse
    
    if request.method == 'POST':
        # Basit sınav oluşturma
        course_id = request.POST.get('course')
        title = request.POST.get('title')
        
        if not course_id or not title:
            messages.error(request, 'Lütfen tüm alanları doldurun.')
            return redirect('create_exam')
        
        course = get_object_or_404(Course, id=course_id, teacher=request.user)
        
        exam = Exam.objects.create(
            course=course,
            title=title,
            description=request.POST.get('description', ''),
            duration=int(request.POST.get('duration', 60)),
            total_questions=int(request.POST.get('total_questions', 10)),
            passing_score=int(request.POST.get('passing_score', 50)),
            start_date=timezone.now(),
            end_date=timezone.now() + timezone.timedelta(days=7),
            created_by=request.user
        )
        
        messages.success(request, 'Sınav oluşturuldu.')
        return redirect('exam_detail', exam_id=exam.id)
    
    # GET request - form göster
    courses = Course.objects.filter(teacher=request.user)
    return render(request, 'courses/create_exam.html', {
        'courses': courses
    })


@login_required
def exam_detail(request, exam_id):
    """Sınav detayı"""
    from .models import Exam, Question, Answer
    from django.utils import timezone
    
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.user.role == User.Roles.TEACHER and exam.created_by != request.user:
        messages.error(request, 'Bu sınava erişim yetkiniz yok.')
        return redirect('exam_list')
    
    # Zamanı geçen sınavlara soru eklenemez kontrolü (tarih ve saat kontrolü)
    now = timezone.now()
    is_exam_passed = now > exam.end_date  # end_date datetime field olduğu için hem tarih hem saat kontrol edilir
    
    # POST request - soru ekleme
    if request.method == 'POST' and request.user.role == User.Roles.TEACHER:
        # Zamanı geçen sınavlara soru eklenemez (tarih ve saat kontrolü)
        if is_exam_passed:
            messages.error(request, '⏰ Zamanı geçen sınavlara soru eklenemez. Sadece mevcut sorular ve sonuçlar görüntülenebilir.')
            return redirect('exam_detail', exam_id=exam.id)
        
        # Soru ekleme işlemi
        question_text = request.POST.get('question_text')
        question_image = request.FILES.get('question_image')
        question_points = int(request.POST.get('question_points', 1))
        answer_count = int(request.POST.get('answer_count', 4))
        correct_answer_index = int(request.POST.get('correct_answer', 0))
        
        if question_text:
            # Son soru numarasını bul
            last_order = Question.objects.filter(exam=exam).order_by('-order').first()
            next_order = (last_order.order + 1) if last_order else 1
            
            # Soruyu oluştur
            question = Question.objects.create(
                exam=exam,
                question_text=question_text,
                question_image=question_image,
                points=question_points,
                order=next_order
            )
            
            # Cevapları oluştur
            for i in range(answer_count):
                answer_text = request.POST.get(f'answer_text_{i}')
                if answer_text:
                    Answer.objects.create(
                        question=question,
                        answer_text=answer_text,
                        is_correct=(i == correct_answer_index)
                    )
            
            messages.success(request, 'Soru başarıyla eklendi.')
            return redirect('exam_detail', exam_id=exam.id)
    
    questions = Question.objects.filter(exam=exam).order_by('order')
    
    return render(request, 'courses/exam_detail.html', {
        'exam': exam,
        'questions': questions,
        'is_exam_passed': is_exam_passed
    })


@login_required
def exam_results(request, exam_id):
    """Sınav sonuçları"""
    from .models import Exam, ExamResult
    exam = get_object_or_404(Exam, id=exam_id, created_by=request.user)
    
    if request.user.role != User.Roles.TEACHER:
        return redirect('my_courses')
    
    results = ExamResult.objects.filter(exam=exam).select_related('student').order_by('-score')
    
    return render(request, 'courses/exam_results.html', {
        'exam': exam,
        'results': results
    })


@login_required
def student_exam_list(request):
    """Öğrenci sınav listesi"""
    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        return redirect('my_courses')
    
    from .models import Exam, Enrollment, ExamResult
    from django.utils import timezone
    
    # Öğrencinin kayıtlı olduğu dersler
    enrollments = Enrollment.objects.filter(
        user=request.user,
        status=Enrollment.Status.APPROVED
    ).values_list('course_id', flat=True)
    
    # Bu derslerdeki TÜM sınavlar (gelecek, aktif, geçmiş)
    now = timezone.now()
    exams = Exam.objects.filter(
        course_id__in=enrollments
    ).select_related('course').order_by('-start_date')
    
    # Sınavların is_active durumunu otomatik güncelle
    for exam in exams:
        if exam.start_date <= now <= exam.end_date:
            if not exam.is_active:
                exam.is_active = True
                exam.save(update_fields=['is_active'])
        elif now > exam.end_date:
            if exam.is_active:
                exam.is_active = False
                exam.save(update_fields=['is_active'])
        elif now < exam.start_date:
            if exam.is_active:
                exam.is_active = False
                exam.save(update_fields=['is_active'])
    
    # Öğrencinin sınav sonuçları
    exam_results = {r.exam_id: r for r in ExamResult.objects.filter(student=request.user)}
    
    exams_with_status = []
    for exam in exams:
        result = exam_results.get(exam.id)
        # Sınav durumunu belirle
        is_future = now < exam.start_date
        is_passed = now > exam.end_date
        can_take = result is None and exam.start_date <= now <= exam.end_date
        
        exams_with_status.append({
            'exam': exam,
            'result': result,
            'can_take': can_take,
            'is_future': is_future,
            'is_passed': is_passed
        })
    
    return render(request, 'courses/student_exam_list.html', {
        'exams_with_status': exams_with_status
    })


@login_required
def take_exam(request, exam_id):
    """Sınavı çöz"""
    from .models import Exam, Question, ExamResult, StudentAnswer
    from django.utils import timezone
    
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        return redirect('my_courses')
    
    # Kayıt kontrolü
    from .models import Enrollment
    enrollment = Enrollment.objects.filter(
        user=request.user,
        course=exam.course,
        status=Enrollment.Status.APPROVED
    ).exists()
    
    if not enrollment:
        messages.error(request, 'Bu sınava erişim yetkiniz yok.')
        return redirect('student_exam_list')
    
    # Sınav zamanı kontrolü
    now = timezone.now()
    if now < exam.start_date:
        messages.error(request, 'Sınav henüz başlamadı.')
        return redirect('student_exam_list')
    
    if now > exam.end_date:
        messages.error(request, 'Sınav süresi dolmuştur.')
        # Zamanı geçen sınavı pasif yap
        exam.is_active = False
        exam.save(update_fields=['is_active'])
        return redirect('student_exam_list')
    
    # Zaten çözülmüş mü?
    existing_result = ExamResult.objects.filter(exam=exam, student=request.user).first()
    if existing_result:
        return redirect('exam_result_view', exam_id=exam.id)
    
    questions = Question.objects.filter(exam=exam).order_by('order')
    
    if request.method == 'POST':
        # Sınavı kaydet
        correct = 0
        wrong = 0
        
        for question in questions:
            answer_id = request.POST.get(f'question_{question.id}')
            if answer_id:
                selected_answer = question.answers.filter(id=answer_id).first()
                is_correct = selected_answer.is_correct if selected_answer else False
                
                StudentAnswer.objects.create(
                    exam_result=None,  # Sonra güncellenecek
                    question=question,
                    selected_answer=selected_answer,
                    is_correct=is_correct
                )
                
                if is_correct:
                    correct += 1
                else:
                    wrong += 1
        
        total = questions.count()
        score = int((correct / total * 100) if total > 0 else 0)
        
        result = ExamResult.objects.create(
            exam=exam,
            student=request.user,
            score=score,
            correct_answers=correct,
            wrong_answers=wrong,
            total_questions=total,
            is_passed=score >= exam.passing_score
        )
        
        # StudentAnswer'ları güncelle
        StudentAnswer.objects.filter(exam_result=None, question__exam=exam).update(exam_result=result)
        
        return redirect('exam_result_view', exam_id=exam.id)
    
    return render(request, 'courses/take_exam.html', {
        'exam': exam,
        'questions': questions
    })


@login_required
def exam_result_view(request, exam_id):
    """Sınav sonucu görüntüle"""
    from .models import Exam, ExamResult, Question, StudentAnswer
    from django.utils import timezone
    exam = get_object_or_404(Exam, id=exam_id)
    
    if request.user.role not in [User.Roles.STUDENT, User.Roles.GUEST_STUDENT]:
        return redirect('my_courses')
    
    # Sınav süresi bitmemişse ve sonuç yoksa erişim yok
    now = timezone.now()
    result = ExamResult.objects.filter(exam=exam, student=request.user).first()
    
    if not result:
        # Sonuç yoksa ve sınav süresi bitmemişse erişim yok
        if now <= exam.end_date:
            messages.error(request, 'Sınav sonuçları henüz görüntülenemez. Sınav süresi bitince sonuçlar görüntülenebilir.')
            return redirect('student_exam_list')
        # Sınav süresi bitmişse ama sonuç yoksa (sınavı çözmemişse) hata mesajı
        messages.error(request, 'Bu sınav için sonuç bulunamadı.')
        return redirect('student_exam_list')
    
    # Sınav süresi bitmemişse ve sonuç varsa erişim var (sınavı çözmüş)
    # Sınav süresi bitmişse sonuçlar görüntülenebilir
    
    # Sorular ve öğrencinin cevaplarını al
    questions = Question.objects.filter(exam=exam).order_by('order').prefetch_related('answers')
    student_answers = {sa.question_id: sa for sa in StudentAnswer.objects.filter(exam_result=result).select_related('selected_answer')}
    
    # Sorular ve cevapları birleştir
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
        'questions_with_answers': questions_with_answers
    })


@login_required
def filter_curriculum_courses(request):
    """Müfredat derslerini filtrele (AJAX)"""
    from django.http import JsonResponse
    from .models import CurriculumCourse
    
    semester_id = request.GET.get('semester_id')
    faculty = request.GET.get('faculty')
    grade = request.GET.get('grade')
    
    courses = CurriculumCourse.objects.all()
    
    if semester_id:
        courses = courses.filter(semester_id=semester_id)
    if faculty:
        courses = courses.filter(faculty=faculty)
    if grade:
        courses = courses.filter(grade=grade)
    
    data = [{'id': c.id, 'name': c.name, 'code': c.code} for c in courses]
    return JsonResponse({'courses': data})


@login_required
def bulk_create_courses(request):
    """Toplu ders oluştur (Admin)"""
    if not request.user.is_superuser:
        messages.error(request, 'Bu işlem için yetkiniz yok.')
        return redirect('admin:index')
    
    messages.info(request, 'Bu özellik henüz tamamlanmadı.')
    return redirect('admin:courses_course_changelist')


