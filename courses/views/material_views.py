# Materyal ile ilgili view'lar — _monolith'ten re-export
from courses.views._monolith import (
    upload_material,
    edit_material,
    course_materials,
    view_material,
    view_material_page,
    delete_material,
    material_download_logs,
    material_download_logs_download,
)

__all__ = [
    'upload_material',
    'edit_material',
    'course_materials',
    'view_material',
    'view_material_page',
    'delete_material',
    'material_download_logs',
    'material_download_logs_download',
]
