"""
Dersler (courses) uygulaması testleri.
Sınav listesi, derslerim, öğretmen paneli ve kayıt (enrollment) erişimleri.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from accounts.models import User
from .models import Course, Enrollment, Exam, Semester


class MyCoursesAccessTest(TestCase):
    """Derslerim sayfası giriş gerektirir."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='student@test.com',
            password='Pass123!',
            role=User.Roles.STUDENT,
        )

    def test_my_courses_requires_login(self):
        """Derslerim sayfası giriş yapılmadan açılmaz (login'e yönlendirilir)."""
        response = self.client.get(reverse('my_courses'), follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn('giris', response.url)

    def test_my_courses_logged_in_returns_200(self):
        """Giriş yapmış öğrenci derslerim sayfasını görür."""
        self.client.login(username='student@test.com', password='Pass123!')
        response = self.client.get(reverse('my_courses'))
        self.assertEqual(response.status_code, 200)


class StudentExamListTest(TestCase):
    """Öğrenci sınav listesi erişimi."""

    def setUp(self):
        self.client = Client()
        self.student = User.objects.create_user(
            email='student@test.com',
            password='Pass123!',
            role=User.Roles.STUDENT,
        )

    def test_student_exam_list_requires_login(self):
        """Sınav listesi giriş gerektirir."""
        response = self.client.get(reverse('student_exam_list'), follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn('giris', response.url)

    def test_student_exam_list_logged_in_returns_200(self):
        """Giriş yapmış öğrenci sınav listesini görür (boş liste olabilir)."""
        self.client.login(username='student@test.com', password='Pass123!')
        response = self.client.get(reverse('student_exam_list'))
        self.assertEqual(response.status_code, 200)


class TeacherPanelAccessTest(TestCase):
    """Öğretmen paneli sadece öğretmen rolü erişebilir."""

    def setUp(self):
        self.client = Client()
        self.teacher = User.objects.create_user(
            email='teacher@test.com',
            password='Pass123!',
            role=User.Roles.TEACHER,
        )
        self.student = User.objects.create_user(
            email='student@test.com',
            password='Pass123!',
            role=User.Roles.STUDENT,
        )

    def test_teacher_panel_teacher_access(self):
        """Öğretmen panel sayfasına erişebilir."""
        self.client.login(username='teacher@test.com', password='Pass123!')
        response = self.client.get(reverse('teacher_panel'))
        self.assertEqual(response.status_code, 200)

    def test_teacher_panel_student_redirected(self):
        """Öğrenci öğretmen paneline erişemez (yönlendirilir)."""
        self.client.login(username='student@test.com', password='Pass123!')
        response = self.client.get(reverse('teacher_panel'), follow=False)
        self.assertEqual(response.status_code, 302)


class EnrollmentTest(TestCase):
    """Kayıt (enrollment) oluşturma ve onay durumu."""

    def setUp(self):
        self.semester = Semester.objects.create(
            academic_year='2024-2025',
            period=Semester.Period.FALL,
        )
        self.teacher = User.objects.create_user(
            email='teacher@test.com',
            password='Pass123!',
            role=User.Roles.TEACHER,
        )
        self.course = Course.objects.create(
            name='Test Dersi',
            teacher=self.teacher,
            semester=self.semester,
            allowed_faculty=Course.Faculty.ENGINEERING,
            allowed_department='Bilgisayar',
            allowed_grade=1,
        )
        self.student = User.objects.create_user(
            email='student@test.com',
            password='Pass123!',
            role=User.Roles.STUDENT,
        )

    def test_enrollment_approved_student_sees_course(self):
        """Onaylı kayıt ile öğrenci derslerimde dersi görür."""
        Enrollment.objects.create(
            user=self.student,
            course=self.course,
            status=Enrollment.Status.APPROVED,
        )
        self.client.login(username='student@test.com', password='Pass123!')
        response = self.client.get(reverse('my_courses'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.course.name)
