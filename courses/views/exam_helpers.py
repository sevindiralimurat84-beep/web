# Sınav ve ders çakışma yardımcıları (exam ve bulk modülleri tarafından kullanılır)
import re
from datetime import time

from courses.models import Course, Exam


def _get_exam_conflict(course, start_date, end_date, exclude_exam_id=None):
    """
    Aynı fakülte/bölüm/sınıf için aynı saat aralığında başka sınav var mı?
    Varsa çakışan Exam döner, yoksa None.
    """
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
