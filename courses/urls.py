from django.urls import path
from .views import (
    my_courses, teacher_panel, join_by_code, approve_enrollment, create_course,
    course_detail, course_detail_by_code, course_attendance,
    upload_material, course_materials, view_material, delete_material,
    request_enrollment, start_course
)

urlpatterns = [
    path('derslerim/', my_courses, name='my_courses'),
    path('hoca/panel/', teacher_panel, name='teacher_panel'),
    path('hoca/ders-olustur/', create_course, name='create_course'),
    path('ders-detay/<int:course_id>/', course_detail, name='course_detail'),
    path('ders-detay-kod/<str:code>/', course_detail_by_code, name='course_detail_by_code'),
    path('katil/', join_by_code, name='join_by_code'),
    path('talep-gonder/<int:course_id>/', request_enrollment, name='request_enrollment'),
    path('onay/<int:enrollment_id>/<str:decision>/', approve_enrollment, name='approve_enrollment'),
    path('yoklama/<int:course_id>/', course_attendance, name='course_attendance'),
    path('materyal-yukle/<int:course_id>/', upload_material, name='upload_material'),
    path('materyaller/<int:course_id>/', course_materials, name='course_materials'),
    path('materyal/<int:material_id>/', view_material, name='view_material'),
    path('materyal-sil/<int:material_id>/', delete_material, name='delete_material'),
    path('ders-baslat/<int:course_id>/', start_course, name='start_course'),
]




