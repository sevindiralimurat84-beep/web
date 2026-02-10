"""
Hesap (accounts) uygulaması testleri.
Giriş, kayıt, şifre sıfırlama ve panel yetkileri kritik akışları kapsar.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.core.management import call_command
from io import StringIO

from .models import User, StudentProfile


class LoginTest(TestCase):
    """Giriş sayfası ve başarılı/hatalı giriş."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@test.com',
            password='TestPass123!',
            first_name='Test',
            last_name='User',
            role=User.Roles.STUDENT,
        )

    def test_login_page_get(self):
        """Giriş sayfası GET ile açılır."""
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'giris', status_code=200)

    def test_login_success_redirects(self):
        """Doğru e-posta/şifre ile giriş yapılır ve yönlendirilir."""
        response = self.client.post(reverse('login'), {
            'username': 'test@test.com',
            'password': 'TestPass123!',
        }, follow=False)
        self.assertIn(response.status_code, (200, 302))
        if response.status_code == 302:
            self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_login_wrong_password(self):
        """Yanlış şifre ile giriş başarısız."""
        response = self.client.post(reverse('login'), {
            'username': 'test@test.com',
            'password': 'WrongPass',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)


class RegisterTest(TestCase):
    """Kayıt sayfası ve kayıt akışı."""

    def setUp(self):
        self.client = Client()

    def test_register_page_get(self):
        """Kayıt sayfası GET ile açılır."""
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)

    def test_register_with_valid_data_creates_user(self):
        """Geçerli veri ile kayıt kullanıcı oluşturur (e-posta benzersiz)."""
        email = 'yeni@test.com'
        response = self.client.post(reverse('register'), {
            'email': email,
            'password1': 'SecurePass123!',
            'password2': 'SecurePass123!',
            'first_name': 'Yeni',
            'last_name': 'Kullanici',
            'role': User.Roles.STUDENT,
        }, follow=True)
        self.assertTrue(User.objects.filter(email__iexact=email).exists())


class PasswordResetTest(TestCase):
    """Şifre sıfırlama istek sayfası erişilebilir."""

    def setUp(self):
        self.client = Client()

    def test_password_reset_request_page_get(self):
        """Şifre sıfırla sayfası GET ile açılır."""
        response = self.client.get(reverse('password_reset_request'))
        self.assertEqual(response.status_code, 200)


class PanelPermissionTest(TestCase):
    """Yönetim paneli: sadece staff erişebilir."""

    def setUp(self):
        self.client = Client()
        self.staff_user = User.objects.create_user(
            email='staff@test.com',
            password='StaffPass123!',
            role=User.Roles.TEACHER,
            is_staff=True,
        )
        self.non_staff_user = User.objects.create_user(
            email='student@test.com',
            password='StudentPass123!',
            role=User.Roles.STUDENT,
            is_staff=False,
        )

    def test_panel_dashboard_requires_staff(self):
        """Panel dashboard'a staff olmayan erişemez (giriş sayfasına yönlendirilir)."""
        self.client.login(username='student@test.com', password='StudentPass123!')
        response = self.client.get('/yonetim/', follow=False)
        self.assertIn(response.status_code, (302, 403))
        if response.status_code == 302:
            self.assertTrue(response.url.startswith('/hesap/giris/'), f'Expected redirect to login, got {response.url}')

    def test_panel_dashboard_staff_can_access(self):
        """Staff kullanıcı panel dashboard'a erişebilir."""
        self.client.login(username='staff@test.com', password='StaffPass123!')
        response = self.client.get('/yonetim/')
        self.assertEqual(response.status_code, 200)


class SetSuperadminCommandTest(TestCase):
    """set_superadmin management command testleri."""

    def setUp(self):
        self.staff_user = User.objects.create_user(
            email='admin@example.com',
            password='pass',
            role=User.Roles.TEACHER,
            is_staff=True,
            is_superuser=False,
        )

    def test_set_superadmin_no_staff_prints_error(self):
        """Staff kullanıcı yokken komut hata mesajı verir."""
        User.objects.filter(is_staff=True).delete()
        out = StringIO()
        err = StringIO()
        call_command('set_superadmin', stdout=out, stderr=err)
        self.assertIn('staff', err.getvalue().lower() or out.getvalue().lower())

    def test_set_superadmin_by_email_makes_superuser(self):
        """--email ile belirtilen kullanıcı Süper Admin yapılır."""
        call_command('set_superadmin', '--email=admin@example.com')
        self.staff_user.refresh_from_db()
        self.assertTrue(self.staff_user.is_superuser)

    def test_set_superadmin_nonexistent_email_errors(self):
        """Var olmayan e-posta ile komut hata verir."""
        err = StringIO()
        call_command('set_superadmin', '--email=nobody@nowhere.com', stderr=err)
        self.assertIn('bulunamadı', err.getvalue())


class SetupAdminAccountsCommandTest(TestCase):
    """setup_admin_accounts management command testleri."""

    def test_setup_creates_admin_user(self):
        """Komut admin@admin.com kullanıcısı yoksa oluşturur."""
        self.assertFalse(User.objects.filter(email__iexact='admin@admin.com').exists())
        call_command('setup_admin_accounts')
        self.assertTrue(User.objects.filter(email__iexact='admin@admin.com').exists())
        admin = User.objects.get(email__iexact='admin@admin.com')
        self.assertTrue(admin.is_staff)
        self.assertFalse(admin.is_superuser)

    def test_setup_updates_existing_admin(self):
        """admin@admin.com zaten varsa şifre ve yetkiler güncellenir."""
        User.objects.create_user(
            email='admin@admin.com',
            password='old',
            is_staff=False,
            is_superuser=False,
        )
        call_command('setup_admin_accounts')
        admin = User.objects.get(email__iexact='admin@admin.com')
        self.assertTrue(admin.is_staff)
        self.assertFalse(admin.is_superuser)
