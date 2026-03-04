# Kayıt (recording) ile ilgili view'lar — _monolith'ten re-export
from courses.views._monolith import (
    recording_list,
    recording_upload,
    view_recording,
    recording_view_logs,
    recording_view_logs_download,
    recording_serve,
)

__all__ = [
    'recording_list',
    'recording_upload',
    'view_recording',
    'recording_view_logs',
    'recording_view_logs_download',
    'recording_serve',
]
