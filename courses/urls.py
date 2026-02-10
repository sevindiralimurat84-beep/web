from django.urls import path
from .views import (
    my_courses, teacher_panel, join_by_code, approve_enrollment, bulk_approve_enrollments, create_course,
    course_detail, course_detail_by_code, course_attendance,
    upload_material, course_materials, view_material, delete_material,
    mark_notification_read, delete_notification, get_notifications, request_enrollment,
    join_meet_and_mark_attendance, start_course, stop_course,
    exam_list, create_exam, exam_edit, exam_detail, exam_question_edit, exam_results,
    student_exam_list, take_exam, exam_result_view,
    filter_curriculum_courses, bulk_create_courses,
)

urlpatterns = [
    path('derslerim/', my_courses, name='my_courses'),
    path('akademisyen/panel/', teacher_panel, name='teacher_panel'),
    path('akademisyen/ders-olustur/', create_course, name='create_course'),
    path('akademisyen/ders-baslat/<int:course_id>/', start_course, name='start_course'),
    path('akademisyen/ders-bitir/<int:course_id>/', stop_course, name='stop_course'),
    path('ders-detay/<int:course_id>/', course_detail, name='course_detail'),
    path('ders-detay-kod/<str:code>/', course_detail_by_code, name='course_detail_by_code'),
    path('katil/', join_by_code, name='join_by_code'),
    path('katilim-talebi/<int:course_id>/', request_enrollment, name='request_enrollment'),
    path('onay/<int:enrollment_id>/<str:decision>/', approve_enrollment, name='approve_enrollment'),
    path('onay/toplu/', bulk_approve_enrollments, name='bulk_approve_enrollments'),
    path('yoklama/<int:course_id>/', course_attendance, name='course_attendance'),
    path('materyal-yukle/<int:course_id>/', upload_material, name='upload_material'),
    path('materyaller/<int:course_id>/', course_materials, name='course_materials'),
    path('materyal/<int:material_id>/', view_material, name='view_material'),
    path('materyal-sil/<int:material_id>/', delete_material, name='delete_material'),
    path('bildirim-okundu/<int:notification_id>/', mark_notification_read, name='mark_notification_read'),
    path('bildirim-sil/<int:notification_id>/', delete_notification, name='delete_notification'),
    path('bildirimler/', get_notifications, name='get_notifications'),
    path('derse-katil/<int:course_id>/', join_meet_and_mark_attendance, name='join_meet_and_mark_attendance'),
    # Sınav URL'leri (Akademisyen)
    path('akademisyen/sinavlar/', exam_list, name='exam_list'),
    path('akademisyen/sinav-olustur/', create_exam, name='create_exam'),
    path('akademisyen/sinav/<int:exam_id>/duzenle/', exam_edit, name='exam_edit'),
    path('akademisyen/sinav/<int:exam_id>/', exam_detail, name='exam_detail'),
    path('akademisyen/sinav/<int:exam_id>/soru/<int:question_id>/duzenle/', exam_question_edit, name='exam_question_edit'),
    path('akademisyen/sinav/<int:exam_id>/sonuclar/', exam_results, name='exam_results'),
    # Sınav URL'leri (Öğrenci)
    path('sinavlar/', student_exam_list, name='student_exam_list'),
    path('sinav/<int:exam_id>/', take_exam, name='take_exam'),
    path('sinav/<int:exam_id>/sonuc/', exam_result_view, name='exam_result_view'),
    
    # Müfredat dersleri filtreleme (AJAX)
    path('mufredat-dersleri/', filter_curriculum_courses, name='filter_curriculum_courses'),
    
    # Admin URL'leri
    path('admin/coklu-ders-ekle/', bulk_create_courses, name='bulk_create_courses'),
]


