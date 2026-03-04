# Ödev ile ilgili view'lar — _monolith'ten re-export
from courses.views._monolith import (
    assignment_list,
    assignment_create,
    assignment_create_person,
    assignment_announcement,
    assignment_edit,
    assignment_detail_teacher,
    assignment_list_student,
    assignment_detail_student,
    assignment_download_material,
    assignment_download_submission_file,
    assignment_material_download_logs,
    assignment_material_download_logs_download,
)

__all__ = [
    'assignment_list',
    'assignment_create',
    'assignment_create_person',
    'assignment_announcement',
    'assignment_edit',
    'assignment_detail_teacher',
    'assignment_list_student',
    'assignment_detail_student',
    'assignment_download_material',
    'assignment_download_submission_file',
    'assignment_material_download_logs',
    'assignment_material_download_logs_download',
]
