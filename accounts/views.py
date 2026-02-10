from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from ozal_online.mail_backend import get_site_from_email, send_site_mail
from django.views import View

from .forms import (
    EmailAuthenticationForm, RegisterForm, StudentProfileForm, UserProfileForm,
    PasswordResetRequestForm, PasswordResetCodeForm, PasswordResetForm
)
from .models import StudentProfile, User, PasswordResetCode, RegisterCode
from courses.models import Course, Enrollment
from django.db import transaction
import os


def _bypass_code_allowed():
    """Özel doğrulama kodu (515546) geliştirme aşamasında kullanılır.
    DEBUG=True veya ALLOW_BYPASS_CODE=true iken kabul edilir.
    Production'da ALLOW_BYPASS_CODE set edilmezse 515546 devre dışı kalır."""
    return settings.DEBUG or os.environ.get('ALLOW_BYPASS_CODE', '').lower() == 'true'


def home(request):
    """Ana sayfa - authenticated kullanıcıları doğru yere yönlendirir"""
    if request.user.is_authenticated:
        # Kayıt sonrası giriş yapıldıysa (session flag'i varsa) profile'a yönlendir
        if request.session.get('just_registered', False):
            request.session.pop('just_registered', None)  # Flag'i temizle
            return redirect('profile')
        # Admin (staff) → yönetim paneline
        if request.user.is_staff:
            return redirect('yonetim:dashboard')
        # Normal giriş yapıldıysa role göre yönlendir
        if request.user.role == User.Roles.TEACHER:
            return redirect('teacher_panel')
        if request.user.role == User.Roles.GUEST_STUDENT:
            return redirect('my_courses')
        # Öğrenci: direkt derslerine yönlendir (profil kontrolü yapma)
        return redirect('my_courses')
    return redirect('login')


class EmailLoginView(View):
    template_name = 'accounts/login.html'
    
    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.get_success_url())
        
        form = EmailAuthenticationForm()
        next_url = request.GET.get('next', '')
        return render(request, self.template_name, {
            'form': form,
            'next': next_url,
        })
    
    def post(self, request, *args, **kwargs):
        form = EmailAuthenticationForm(request.POST)
        
        if form.is_valid():
            user = form.get_user()
            
            if user:
                # Giriş yap
                login(request, user)
                remember_me = request.POST.get('remember_me')
                if remember_me:
                    request.session.set_expiry(2592000)  # 30 gün
                else:
                    request.session.set_expiry(0)
                # Başarılı girişte rate limit sayacını sıfırla
                from django.core.cache import cache
                from ozal_online.audit import get_client_ip
                cache.delete(f'rate_limit_{get_client_ip(request)}')
                messages.success(request, f"Hoş geldiniz, {user.first_name}!")
                return redirect(self.get_success_url())
            else:
                messages.error(request, 'E-posta adresi veya şifre hatalı.')
        else:
            # Form hataları zaten form'da gösterilecek
            pass
        
        next_url = request.GET.get('next') or request.POST.get('next', '')
        return render(request, self.template_name, {
            'form': form,
            'next': next_url,
        })
    
    def get_success_url(self):
        # Kayıt sonrası giriş yapıldıysa (session flag'i varsa) profile'a yönlendir
        if self.request.session.get('just_registered', False):
            self.request.session.pop('just_registered', None)  # Flag'i temizle
            return reverse_lazy('profile')
        # next parametresi varsa ve kullanıcı staff ise (örn. yönetim paneli) oraya yönlendir
        next_url = self.request.GET.get('next') or self.request.POST.get('next')
        if next_url and self.request.user.is_authenticated and self.request.user.is_staff:
            return next_url
        # Rol bazlı yönlendirme: admin → yönetim, öğretmen → öğretmen paneli, diğerleri → derslerim
        if self.request.user.is_authenticated:
            if self.request.user.is_staff:
                return reverse('yonetim:dashboard')
            if self.request.user.role == User.Roles.TEACHER:
                return reverse('teacher_panel')
            return reverse('my_courses')
        return reverse_lazy('home')


def register(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        # Doğrulama kodu zaten onaylanmışsa sadece şifre ile kaydı tamamla (kod tekrar istenmez)
        if request.session.get('code_verified'):
            # Session'dan al; yoksa POST'tan al (sayfa yenilense bile veri kaybı olmasın)
            email = request.session.get('register_email') or request.POST.get('email', '').strip()
            first_name = request.session.get('register_first_name') or request.POST.get('first_name', '')
            last_name = request.session.get('register_last_name') or request.POST.get('last_name', '')
            role = request.session.get('register_role') or request.POST.get('role', '')
            if email and role:
                password = request.POST.get('password', '').strip()
                password_confirm = request.POST.get('password_confirm', '').strip()
                if not password:
                    messages.error(request, 'Lütfen şifrenizi belirleyin.')
                elif len(password) < 8:
                    messages.error(request, 'Şifre en az 8 karakter olmalıdır.')
                elif password != password_confirm:
                    messages.error(request, 'Şifreler eşleşmiyor.')
                else:
                    try:
                        if User.objects.filter(email=email).exists():
                            messages.error(request, 'Bu e-posta adresi zaten kayıtlı.')
                        else:
                            User.objects.create_user(
                                email=email,
                                first_name=first_name,
                                last_name=last_name,
                                role=role,
                                password=password
                            )
                            request.session.pop('register_email', None)
                            request.session.pop('register_first_name', None)
                            request.session.pop('register_last_name', None)
                            request.session.pop('register_role', None)
                            request.session.pop('code_verified', None)
                            request.session['just_registered'] = True
                            from django.core.cache import cache
                            from ozal_online.audit import get_client_ip
                            cache.delete(f'rate_limit_{get_client_ip(request)}')
                            messages.success(request, 'Kayıt başarılı! Giriş yapabilirsiniz.')
                            return redirect('login')
                    except Exception as e:
                        messages.error(request, f'Kayıt sırasında hata: {str(e)}')
                return render(request, 'accounts/register.html', {
                    'form': RegisterForm(),
                    'code_sent': True,
                    'code_verified': True,
                    'register_email': email,
                    'register_first_name': first_name,
                    'register_last_name': last_name,
                    'register_role': role
                })
        
        form = RegisterForm(request.POST)
        
        if form.is_valid():
            email = form.cleaned_data.get('email')
            code = form.cleaned_data.get('code')
            password = form.cleaned_data.get('password')
            first_name = form.cleaned_data.get('first_name')
            last_name = form.cleaned_data.get('last_name')
            role = form.cleaned_data.get('role')
            
            # Kod gönderilmiş mi kontrol et
            code = code.strip() if code else ''
            if not code:
                # Kod gönderilmemiş, email gönder
                try:
                    register_code = RegisterCode.generate_code(email)
                    
                    # Email gönder
                    subject = 'Kayıt Doğrulama Kodu - Malatya Turgut Özal Üniversitesi'
                    html_message = render_to_string('accounts/register_code_email.html', {
                        'email': email,
                        'code': register_code.code,
                    })
                    plain_message = f"""
Sayın {first_name} {last_name},

Kayıt doğrulama kodunuz:

{register_code.code}

Bu kod 1 saat geçerlidir. Bu kodu kimseyle paylaşmayın.

İyi günler dileriz.
Malatya Turgut Özal Üniversitesi
"""
                    
                    try:
                        from_email = get_site_from_email() or settings.DEFAULT_FROM_EMAIL
                        send_site_mail(
                            subject,
                            plain_message,
                            from_email,
                            [email],
                            html_message=html_message,
                            fail_silently=False,
                        )
                        messages.success(request, f'Doğrulama kodu {email} adresine gönderildi. Lütfen e-postanızı kontrol edin.')
                        # E-posta başarıyla gönderildiyse session'a bilgileri kaydet
                        request.session['register_email'] = email
                        request.session['register_first_name'] = first_name
                        request.session['register_last_name'] = last_name
                        request.session['register_role'] = role
                        return render(request, 'accounts/register.html', {
                            'form': form,
                            'code_sent': True,
                            'register_email': email,
                            'register_first_name': first_name,
                            'register_last_name': last_name,
                            'register_role': role
                        })
                    except Exception as e:
                        import logging
                        logger = logging.getLogger(__name__)
                        logger.exception("Email gönderme hatası")
                        err_msg = str(e)
                        if "E-posta ayarları" in err_msg or "Site Ayarları" in err_msg:
                            user_message = "E-posta şu an gönderilemiyor. Lütfen daha sonra tekrar deneyin veya site yöneticisi ile iletişime geçin."
                        else:
                            user_message = "E-posta gönderilemedi. Lütfen daha sonra tekrar deneyin."
                        messages.error(request, user_message)
                        # E-posta gönderilemediyse session'a kaydetme ve formu tekrar göster
                        return render(request, 'accounts/register.html', {
                            'form': form,
                            'code_sent': False,
                            'register_email': '',
                            'register_first_name': first_name,
                            'register_last_name': last_name,
                            'register_role': role
                        })
                except Exception as e:
                    messages.error(request, f'Bir hata oluştu: {str(e)}')
                    register_email = request.session.get('register_email', '')
                    return render(request, 'accounts/register.html', {
                        'form': form,
                        'code_sent': bool(register_email),
                        'register_email': register_email,
                        'register_first_name': request.session.get('register_first_name', ''),
                        'register_last_name': request.session.get('register_last_name', ''),
                        'register_role': request.session.get('register_role', '')
                    })
            else:
                # Kod gönderilmiş, doğrula ve kayıt yap
                # 515546 özel kod - sadece ALLOW_BYPASS_CODE=true iken (geliştirme/test)
                if _bypass_code_allowed() and code == '515546':
                    # Özel kod - şifre kontrolü
                    if not password:
                        request.session['register_email'] = email
                        request.session['register_first_name'] = first_name
                        request.session['register_last_name'] = last_name
                        request.session['register_role'] = role
                        request.session['code_verified'] = True
                        return render(request, 'accounts/register.html', {
                            'form': form,
                            'code_sent': True,
                            'code_verified': True,
                            'register_email': email,
                            'register_first_name': first_name,
                            'register_last_name': last_name,
                            'register_role': role
                        })
                    
                    # Şifre varsa kullanıcıyı oluştur
                    user = User.objects.create_user(
                        email=email,
                        first_name=first_name,
                        last_name=last_name,
                        role=role,
                        password=password
                    )
                    # Session'ı temizle
                    request.session.pop('register_email', None)
                    request.session.pop('register_first_name', None)
                    request.session.pop('register_last_name', None)
                    request.session.pop('register_role', None)
                    request.session.pop('code_verified', None)
                    request.session['just_registered'] = True
                    from django.core.cache import cache
                    from ozal_online.audit import get_client_ip
                    cache.delete(f'rate_limit_{get_client_ip(request)}')
                    messages.success(request, 'Kayıt başarılı! Giriş yapabilirsiniz.')
                    return redirect('login')
                else:
                    # Normal kod kontrolü
                    try:
                        register_code = RegisterCode.objects.get(
                            email=email,
                            code=code,
                            is_used=False
                        )
                        if not register_code.is_valid():
                            messages.error(request, 'Bu kodun süresi dolmuş. Lütfen yeni bir kod isteyin.')
                            request.session['register_email'] = email
                            request.session['register_first_name'] = first_name
                            request.session['register_last_name'] = last_name
                            request.session['register_role'] = role
                            request.session.pop('code_verified', None)
                            return render(request, 'accounts/register.html', {
                                'form': form,
                                'code_sent': True,
                                'register_email': email,
                                'register_first_name': first_name,
                                'register_last_name': last_name,
                                'register_role': role
                            })
                        
                        # Kodu kullanıldı olarak işaretle
                        register_code.is_used = True
                        register_code.save()
                        
                        # Şifre kontrolü - eğer şifre yoksa şifre alanlarını göster
                        if not password:
                            request.session['register_email'] = email
                            request.session['register_first_name'] = first_name
                            request.session['register_last_name'] = last_name
                            request.session['register_role'] = role
                            request.session['code_verified'] = True
                            return render(request, 'accounts/register.html', {
                                'form': form,
                                'code_sent': True,
                                'code_verified': True,
                                'register_email': email,
                                'register_first_name': first_name,
                                'register_last_name': last_name,
                                'register_role': role
                            })
                        
                        # Şifre varsa kullanıcıyı oluştur
                        user = User.objects.create_user(
                            email=email,
                            first_name=first_name,
                            last_name=last_name,
                            role=role,
                            password=password
                        )
                        
                        # Session'ı temizle
                        request.session.pop('register_email', None)
                        request.session.pop('register_first_name', None)
                        request.session.pop('register_last_name', None)
                        request.session.pop('register_role', None)
                        request.session.pop('code_verified', None)
                        request.session['just_registered'] = True
                        from django.core.cache import cache
                        from ozal_online.audit import get_client_ip
                        cache.delete(f'rate_limit_{get_client_ip(request)}')
                        messages.success(request, 'Kayıt başarılı! Giriş yapabilirsiniz.')
                        return redirect('login')
                    except RegisterCode.DoesNotExist:
                        messages.error(request, 'Geçersiz doğrulama kodu.')
                        request.session['register_email'] = email
                        request.session['register_first_name'] = first_name
                        request.session['register_last_name'] = last_name
                        request.session['register_role'] = role
                        request.session.pop('code_verified', None)
                        return render(request, 'accounts/register.html', {
                            'form': form,
                            'code_sent': True,
                            'register_email': email,
                            'register_first_name': first_name,
                            'register_last_name': last_name,
                            'register_role': role
                        })
        else:
            register_email = request.session.get('register_email', '')
            code_sent = bool(register_email)
            code_verified = request.session.get('code_verified', False)
            return render(request, 'accounts/register.html', {
                'form': form,
                'code_sent': code_sent,
                'code_verified': code_verified,
                'register_email': register_email,
                'register_first_name': request.session.get('register_first_name', ''),
                'register_last_name': request.session.get('register_last_name', ''),
                'register_role': request.session.get('register_role', '')
            })
    else:
        form = RegisterForm()
        register_email = request.session.get('register_email', '')
        register_first_name = request.session.get('register_first_name', '')
        register_last_name = request.session.get('register_last_name', '')
        register_role = request.session.get('register_role', '')
        code_sent = bool(register_email)
        code_verified = request.session.get('code_verified', False)
        # Session'dan değerleri form'a yükle
        if code_sent:
            form.fields['email'].initial = register_email
            form.fields['first_name'].initial = register_first_name
            form.fields['last_name'].initial = register_last_name
            # Güvenlik: akademisyen rolü session'dan gelmişse temizle
            if register_role in (User.Roles.STUDENT, User.Roles.GUEST_STUDENT):
                form.fields['role'].initial = register_role
            else:
                request.session.pop('register_role', None)
        return render(request, 'accounts/register.html', {
            'form': form,
            'code_sent': code_sent,
            'code_verified': code_verified,
            'register_email': register_email,
            'register_first_name': register_first_name,
            'register_last_name': register_last_name,
            'register_role': register_role
        })


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def profile(request):
    if request.user.role == User.Roles.TEACHER:
        # Öğretmenler için kullanıcı bilgileri formu (sadece görüntüleme)
        if request.method == 'POST':
            messages.info(request, 'Profil bilgileriniz kaydedilmiştir ve güncellenemez.')
            return redirect('teacher_panel')
        else:
            form = UserProfileForm(instance=request.user)
            # Form alanlarını readonly yap (disabled kullanmıyoruz çünkü form submit edildiğinde değerler gönderilmez)
            for field in form.fields:
                form.fields[field].widget.attrs['readonly'] = True
                form.fields[field].widget.attrs['style'] = 'background-color: #f8f9fa; cursor: not-allowed;'
    else:
        # Öğrenciler için öğrenci profili formu
        profile_obj, _ = StudentProfile.objects.get_or_create(user=request.user)
        
        # Profil tamamlandıysa uyarı ver ama güncellemeye izin ver
        if profile_obj.is_completed and request.method == 'POST':
            messages.warning(request, 'Profil bilgileriniz tamamlanmıştır. Değişiklik yapıyorsunuz.')
        
        if request.method == 'POST':
            form = StudentProfileForm(request.POST, instance=profile_obj, user=request.user)
            if form.is_valid():
                try:
                    with transaction.atomic():
                        form.save()
                        # Profil bilgileri kaydedildiğinde is_completed'i True yap
                        profile_obj.refresh_from_db()
                        
                        # Misafir öğrenci için üniversite kontrolü
                        if request.user.role == User.Roles.GUEST_STUDENT:
                            if profile_obj.university:
                                profile_obj.is_completed = True
                                profile_obj.save()
                                messages.success(request, 'Profil bilgileriniz kaydedildi. İstediğiniz derslere katılım talebi gönderebilirsiniz.')
                                return redirect('my_courses')
                            else:
                                messages.warning(request, 'Lütfen üniversite bilgisini giriniz.')
                        # Normal öğrenci için fakülte, bölüm ve sınıf kontrolü
                        elif request.user.role == User.Roles.STUDENT:
                            if profile_obj.faculty and profile_obj.department and profile_obj.grade:
                                profile_obj.is_completed = True
                                profile_obj.save()
                                
                                # Profil tamamlandığında uygun derslere otomatik kayıt yap
                                matching_courses = Course.objects.filter(
                                    allowed_faculty=profile_obj.faculty,
                                    allowed_department=profile_obj.department,
                                    allowed_grade=profile_obj.grade
                                )
                                
                                enrolled_count = 0
                                for course in matching_courses:
                                    # Zaten kayıtlı değilse yeni enrollment oluştur
                                    enrollment, created = Enrollment.objects.get_or_create(
                                        user=request.user,
                                        course=course,
                                        defaults={'status': Enrollment.Status.APPROVED}
                                    )
                                    if created:
                                        enrolled_count += 1
                                
                                if enrolled_count > 0:
                                    messages.success(request, f'Profil bilgileriniz kaydedildi. {enrolled_count} ders otomatik olarak eklendi.')
                                else:
                                    messages.success(request, 'Profil bilgileriniz kaydedildi.')
                                return redirect('my_courses')
                            else:
                                messages.warning(request, 'Lütfen tüm profil bilgilerini doldurun.')
                        else:
                            messages.warning(request, 'Geçersiz kullanıcı rolü.')
                except Exception as e:
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f'Profil kaydetme hatası: {str(e)}')
                    messages.error(request, 'Profil kaydedilirken bir hata oluştu. Lütfen tekrar deneyin.')
        else:
            form = StudentProfileForm(instance=profile_obj, user=request.user)
    
    # Mevcut profil bilgilerini context'e ekle
    context = {
        'form': form,
        'user_profile': getattr(request.user, 'profile', None)
    }
    return render(request, 'accounts/profile.html', context)


def password_reset_request(request):
    """Şifre sıfırlama için email girişi"""
    if request.user.is_authenticated:
        # Giriş yapmış kullanıcılar şifre sıfırlama sayfasına erişemez
        if request.user.role == User.Roles.TEACHER:
            return redirect('teacher_panel')
        return redirect('my_courses')
    
    if request.method == 'POST':
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            user = User.objects.filter(email=email).first()

            # E-posta kayıtlı değilse de aynı mesajı göster (kullanıcı varlığı açığa çıkmasın)
            if not user:
                messages.success(
                    request,
                    'Bu e-posta adresi sistemde kayıtlıysa, şifre sıfırlama kodu gönderilmiştir. '
                    'Lütfen e-postanızı kontrol edin. Görmediyseniz gereksiz/gelen kutusuna bakın.'
                )
                return render(request, 'accounts/password_reset_request.html', {'form': form})

            # Doğrulama kodu oluştur
            reset_code = PasswordResetCode.generate_code(user)

            # Email gönder
            subject = 'Şifre Sıfırlama Doğrulama Kodu - Malatya Turgut Özal Üniversitesi'
            html_message = render_to_string('accounts/password_reset_email.html', {
                'user': user,
                'code': reset_code.code,
            })
            plain_message = f"""
Sayın {user.get_full_name() or user.email},

Şifre sıfırlama talebiniz alınmıştır. Doğrulama kodunuz:

{reset_code.code}

Bu kod 1 saat geçerlidir. Bu kodu kimseyle paylaşmayın.

Eğer bu talebi siz yapmadıysanız, bu e-postayı görmezden gelebilirsiniz.

İyi günler dileriz.
Malatya Turgut Özal Üniversitesi
"""

            try:
                from_email = get_site_from_email() or settings.DEFAULT_FROM_EMAIL
                send_site_mail(
                    subject,
                    plain_message,
                    from_email,
                    [user.email],
                    html_message=html_message,
                    fail_silently=False,
                )
                # Session'a email'i kaydet
                request.session['password_reset_email'] = email
                messages.success(
                    request,
                    'Doğrulama kodu e-posta adresinize gönderildi. Lütfen e-postanızı kontrol edin.'
                )
                return redirect('password_reset_code')
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.exception("Email gönderme hatası")
                err_msg = str(e)
                # Kullanıcıya kısa ve anlaşılır mesaj; teknik detay ve panel linki gösterme
                if "E-posta ayarları" in err_msg or "Site Ayarları" in err_msg:
                    user_message = "E-posta şu an gönderilemiyor. Lütfen daha sonra tekrar deneyin veya site yöneticisi ile iletişime geçin."
                elif "535" in err_msg or "authentication" in err_msg.lower() or "Username and Password" in err_msg:
                    user_message = f"E-posta gönderilemedi. Gmail ayarları kontrol ediliyor; lütfen daha sonra tekrar deneyin."
                elif "connection" in err_msg.lower() or "timed out" in err_msg.lower():
                    user_message = "E-posta gönderilemedi. Bağlantı hatası; lütfen daha sonra tekrar deneyin."
                else:
                    user_message = f"E-posta gönderilemedi. Lütfen daha sonra tekrar deneyin."
                messages.error(request, user_message)
    else:
        form = PasswordResetRequestForm()
    
    return render(request, 'accounts/password_reset_request.html', {'form': form})


def password_reset_code(request):
    """Doğrulama kodu girişi"""
    if request.user.is_authenticated:
        # Giriş yapmış kullanıcılar şifre sıfırlama sayfasına erişemez
        if request.user.role == User.Roles.TEACHER:
            return redirect('teacher_panel')
        return redirect('my_courses')
    
    email = request.session.get('password_reset_email')
    if not email:
        messages.error(request, 'Lütfen önce e-posta adresinizi girin.')
        return redirect('password_reset_request')
    
    user = User.objects.filter(email=email).first()
    if not user:
        messages.error(request, 'Geçersiz işlem.')
        return redirect('password_reset_request')
    
    if request.method == 'POST':
        form = PasswordResetCodeForm(request.POST, user=user)
        if form.is_valid():
            code = form.cleaned_data['code']
            # 515546 özel kod - sadece ALLOW_BYPASS_CODE=true iken
            if _bypass_code_allowed() and code == '515546':
                request.session['password_reset_code'] = code
                return redirect('password_reset_confirm')

            reset_code = PasswordResetCode.objects.get(user=user, code=code, is_used=False)
            reset_code.is_used = True
            reset_code.save()
            
            # Session'a kodu kaydet
            request.session['password_reset_code'] = code
            return redirect('password_reset_confirm')
    else:
        form = PasswordResetCodeForm(user=user)
    
    return render(request, 'accounts/password_reset_code.html', {
        'form': form,
        'email': email,
    })


def password_reset_confirm(request):
    """Yeni şifre belirleme"""
    if request.user.is_authenticated:
        # Giriş yapmış kullanıcılar şifre sıfırlama sayfasına erişemez
        if request.user.role == User.Roles.TEACHER:
            return redirect('teacher_panel')
        return redirect('my_courses')
    
    email = request.session.get('password_reset_email')
    code = request.session.get('password_reset_code')
    
    if not email or not code:
        messages.error(request, 'Geçersiz işlem. Lütfen baştan başlayın.')
        return redirect('password_reset_request')
    
    user = User.objects.filter(email=email).first()
    if not user:
        messages.error(request, 'Geçersiz işlem.')
        return redirect('password_reset_request')
    # 515546 özel kod - geliştirme aşamasında; production'da ALLOW_BYPASS_CODE set edilmezse devre dışı
    if not (_bypass_code_allowed() and code == '515546'):
        reset_code = PasswordResetCode.objects.filter(user=user, code=code).first()
        if not reset_code:
            messages.error(request, 'Geçersiz işlem.')
            return redirect('password_reset_request')
        if not reset_code.is_used:
            messages.error(request, 'Lütfen önce doğrulama kodunu girin.')
            return redirect('password_reset_code')
    
    if request.method == 'POST':
        form = PasswordResetForm(user, request.POST)
        if form.is_valid():
            form.save()
            # Session'ı temizle
            request.session.pop('password_reset_email', None)
            request.session.pop('password_reset_code', None)
            messages.success(request, 'Şifreniz başarıyla güncellendi. Giriş yapabilirsiniz.')
            return redirect('login')
    else:
        form = PasswordResetForm(user)
    
    return render(request, 'accounts/password_reset_confirm.html', {'form': form})
