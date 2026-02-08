# Ortam bazlı ayırım: base + development veya production
# DJANGO_SETTINGS_MODULE=ozal_online.settings kullanılmaya devam eder.
from .base import *

import os
if os.environ.get('DEBUG', 'True') == 'True':
    from . import development
else:
    from . import production
