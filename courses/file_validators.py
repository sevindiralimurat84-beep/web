"""
Dosya yükleme güvenlik validatörleri
"""
import os
from django.core.exceptions import ValidationError
from django.conf import settings

# İzin verilen dosya tipleri
ALLOWED_VIDEO_EXTENSIONS = ['.mp4', '.avi', '.mov', '.mkv', '.webm']
ALLOWED_PDF_EXTENSIONS = ['.pdf']
ALLOWED_SLIDES_EXTENSIONS = ['.ppt', '.pptx']
ALLOWED_DOCUMENT_EXTENSIONS = ['.doc', '.docx']
ALLOWED_IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.webp']

# Maksimum dosya boyutları (byte cinsinden)
MAX_VIDEO_SIZE = 500 * 1024 * 1024  # 500MB
MAX_PDF_SIZE = 50 * 1024 * 1024  # 50MB
MAX_SLIDES_SIZE = 100 * 1024 * 1024  # 100MB
MAX_DOCUMENT_SIZE = 50 * 1024 * 1024  # 50MB
MAX_IMAGE_SIZE = 20 * 1024 * 1024  # 20MB

# Tehlikeli dosya uzantıları
DANGEROUS_EXTENSIONS = [
    '.exe', '.bat', '.cmd', '.com', '.pif', '.scr', '.vbs', '.js',
    '.jar', '.app', '.deb', '.pkg', '.rpm', '.dmg', '.deb',
    '.sh', '.bash', '.zsh', '.ps1', '.py', '.php', '.rb', '.pl'
]


def validate_file_extension(value, material_type):
    """Dosya uzantısını kontrol et"""
    ext = os.path.splitext(value.name)[1].lower()

    allowed_map = {
        'video': ALLOWED_VIDEO_EXTENSIONS,
        'pdf': ALLOWED_PDF_EXTENSIONS,
        'slides': ALLOWED_SLIDES_EXTENSIONS,
        'document': ALLOWED_DOCUMENT_EXTENSIONS,
        'image': ALLOWED_IMAGE_EXTENSIONS,
    }
    if material_type in allowed_map:
        if ext not in allowed_map[material_type]:
            raise ValidationError(
                f'Bu materyal türü için izin verilen uzantılar: {", ".join(allowed_map[material_type])}'
            )

    # Tehlikeli uzantıları kontrol et
    if ext in DANGEROUS_EXTENSIONS:
        raise ValidationError('Bu dosya tipi güvenlik nedeniyle yüklenemez.')


def validate_file_size(value, material_type):
    """Dosya boyutunu kontrol et"""
    size_map = {
        'video': MAX_VIDEO_SIZE,
        'pdf': MAX_PDF_SIZE,
        'slides': MAX_SLIDES_SIZE,
        'document': MAX_DOCUMENT_SIZE,
        'image': MAX_IMAGE_SIZE,
    }
    if material_type in size_map and value.size > size_map[material_type]:
        raise ValidationError(
            f'Bu materyal türü için maksimum dosya boyutu: {size_map[material_type] / (1024*1024):.0f}MB.'
        )


def validate_file_content(value):
    """Dosya içeriğini kontrol et (basit MIME type kontrolü)"""
    ext = os.path.splitext(value.name)[1].lower()
    value.seek(0)
    header = value.read(10)
    value.seek(0)

    if ext == '.pdf' and not header.startswith(b'%PDF'):
        raise ValidationError('Geçersiz PDF dosyası.')
    if ext in ALLOWED_VIDEO_EXTENSIONS and len(header) < 4:
        raise ValidationError('Geçersiz video dosyası.')
    # Slayt, döküman, görsel: ZIP tabanlı (pptx, docx) veya binary - ek strict kontrol yapılmıyor

























