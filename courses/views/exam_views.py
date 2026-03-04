# Sınav ile ilgili view'lar — _monolith'ten re-export
from courses.views._monolith import (
    exam_list,
    create_exam,
    exam_edit,
    exam_detail,
    exam_question_edit,
    exam_results,
    exam_results_download,
    exam_result_grade,
    student_exam_list,
    take_exam,
    exam_result_view,
)

__all__ = [
    'exam_list',
    'create_exam',
    'exam_edit',
    'exam_detail',
    'exam_question_edit',
    'exam_results',
    'exam_results_download',
    'exam_result_grade',
    'student_exam_list',
    'take_exam',
    'exam_result_view',
]
