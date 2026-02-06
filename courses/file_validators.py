"""
Dosya yükleme güvenlik validatörleri
"""
import os
from django.core.exceptions import ValidationError
from django.conf import settings

# İzin verilen dosya tipleri
ALLOWED_VIDEO_EXTENSIONS = ['.mp4', '.avi', '.mov', '.mkv', '.webm']
ALLOWED_PDF_EXTENSIONS = ['.pdf']

# Maksimum dosya boyutları (byte cinsinden)
MAX_VIDEO_SIZE = 500 * 1024 * 1024  # 500MB
MAX_PDF_SIZE = 50 * 1024 * 1024  # 50MB

# Tehlikeli dosya uzantıları
DANGEROUS_EXTENSIONS = [
    '.exe', '.bat', '.cmd', '.com', '.pif', '.scr', '.vbs', '.js',
    '.jar', '.app', '.deb', '.pkg', '.rpm', '.dmg', '.deb',
    '.sh', '.bash', '.zsh', '.ps1', '.py', '.php', '.rb', '.pl'
]


def validate_file_extension(value, material_type):
    """Dosya uzantısını kontrol et"""
    ext = os.path.splitext(value.name)[1].lower()
    
    if material_type == 'video':
        if ext not in ALLOWED_VIDEO_EXTENSIONS:
            raise ValidationError(
                f'Video dosyası için izin verilen uzantılar: {", ".join(ALLOWED_VIDEO_EXTENSIONS)}'
            )
    elif material_type == 'pdf':
        if ext not in ALLOWED_PDF_EXTENSIONS:
            raise ValidationError(
                f'PDF dosyası için izin verilen uzantı: {ALLOWED_PDF_EXTENSIONS[0]}'
            )
    
    # Tehlikeli uzantıları kontrol et
    if ext in DANGEROUS_EXTENSIONS:
        raise ValidationError('Bu dosya tipi güvenlik nedeniyle yüklenemez.')


def validate_file_size(value, material_type):
    """Dosya boyutunu kontrol et"""
    if material_type == 'video':
        if value.size > MAX_VIDEO_SIZE:
            raise ValidationError(
                f'Video dosyası maksimum {MAX_VIDEO_SIZE / (1024*1024):.0f}MB olabilir.'
            )
    elif material_type == 'pdf':
        if value.size > MAX_PDF_SIZE:
            raise ValidationError(
                f'PDF dosyası maksimum {MAX_PDF_SIZE / (1024*1024):.0f}MB olabilir.'
            )


def validate_file_content(value):
    """Dosya içeriğini kontrol et (basit MIME type kontrolü)"""
    # Dosya adından uzantıyı al
    ext = os.path.splitext(value.name)[1].lower()
    
    # Dosya başlığını oku (ilk birkaç byte)
    value.seek(0)
    header = value.read(10)
    value.seek(0)
    
    # PDF kontrolü (%PDF)
    if ext == '.pdf' and not header.startswith(b'%PDF'):
        raise ValidationError('Geçersiz PDF dosyası.')
    
    # Video kontrolü (basit - daha gelişmiş için python-magic kullanılabilir)
    if ext in ALLOWED_VIDEO_EXTENSIONS:
        # Video dosyaları genellikle binary başlar
        if len(header) < 4:
            raise ValidationError('Geçersiz video dosyası.')

























