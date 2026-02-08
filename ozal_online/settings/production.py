# Production ortamı overrides (base'den sonra yüklenir)
# DEBUG=False ve SECRET_KEY env'den base'de zaten okunuyor
# Ek production-only ayarlar buraya eklenebilir (örn. Redis cache, log level)
import os

# Çoklu sunucu/worker kullanımında paylaşımlı cache (session, rate limit, bildirim cache tutarlılığı)
# REDIS_URL set edilirse Redis kullanılır; yoksa base'deki LocMemCache kalır.
# Redis için: pip install redis (Django 4.0+ yerel RedisCache destekler)
_redis_url = os.environ.get('REDIS_URL')
if _redis_url:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': _redis_url,
            'OPTIONS': {},
            'KEY_PREFIX': 'ozal',
            'TIMEOUT': 300,
        }
    }
    # Session'ı da Redis'ta tutmak için (opsiyonel, tutarlılık için önerilir):
    # SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
    # SESSION_CACHE_ALIAS = 'default'

# Log: Production'da dosyaya yazma; LOG_LEVEL ve LOG_DIR ortam değişkeni ile
_log_level = os.environ.get('LOG_LEVEL', 'WARNING').upper()
_log_dir = os.environ.get('LOG_DIR', '').strip()
if _log_level not in ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'):
    _log_level = 'WARNING'
if _log_dir:
    _log_path = os.path.join(_log_dir, 'django.log')
    LOGGING = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'verbose': {'format': '{levelname} {asctime} {module} {message}', 'style': '{'},
        },
        'handlers': {
            'file': {
                'level': _log_level,
                'class': 'logging.FileHandler',
                'filename': _log_path,
                'formatter': 'verbose',
            },
        },
        'root': {'level': _log_level, 'handlers': ['file']},
    }
