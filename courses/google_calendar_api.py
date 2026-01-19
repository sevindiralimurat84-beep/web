"""
Google Calendar API entegrasyonu
Google Meet toplantıları oluşturmak için kullanılır
"""
import os
import pickle
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

# Google Calendar API scope
SCOPES = ['https://www.googleapis.com/auth/calendar']

# Token ve credentials dosya yolları - SiteSettings'ten alınacak
BASE_DIR = Path(__file__).resolve().parent.parent

def get_credentials_path():
    """SiteSettings'ten credentials dosya yolunu al"""
    try:
        from ozal_online.models import SiteSettings
        site_settings = SiteSettings.load()
        if site_settings.google_credentials_file:
            return BASE_DIR / site_settings.google_credentials_file
    except:
        pass
    return BASE_DIR / 'credentials.json'

def get_token_path():
    """SiteSettings'ten token dosya yolunu al"""
    try:
        from ozal_online.models import SiteSettings
        site_settings = SiteSettings.load()
        if site_settings.google_token_file:
            return BASE_DIR / site_settings.google_token_file
    except:
        pass
    return BASE_DIR / 'token.pickle'

CREDENTIALS_FILE = get_credentials_path()
TOKEN_FILE = get_token_path()


def get_google_credentials():
    """
    Google OAuth credentials'ları alır veya yeniler
    Returns: Credentials object veya None
    """
    # SiteSettings'ten Google Meet aktif mi kontrol et
    try:
        from ozal_online.models import SiteSettings
        site_settings = SiteSettings.load()
        if not site_settings.google_meet_enabled:
            logger.info("Google Meet devre dışı")
            return None
    except:
        pass
    
    # Dosya yollarını güncelle
    credentials_file = get_credentials_path()
    token_file = get_token_path()
    
    creds = None
    
    # Token dosyası varsa yükle
    if token_file.exists():
        try:
            with open(token_file, 'rb') as token:
                creds = pickle.load(token)
        except Exception as e:
            logger.error(f"Token dosyası yüklenirken hata: {e}")
    
    # Credentials geçersizse veya yoksa yenile
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                logger.info("Token expire olmuş, yenileniyor...")
                creds.refresh(Request())
                logger.info("Token başarıyla yenilendi")
            except Exception as e:
                logger.error(f"Token yenilenirken hata: {e}")
                creds = None
        
        # Yeni credentials al
        if not creds:
            if not credentials_file.exists():
                logger.warning(f"Credentials dosyası bulunamadı: {credentials_file}")
                return None
            
            try:
                logger.info(f"Yeni OAuth flow başlatılıyor, credentials: {credentials_file}")
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(credentials_file), SCOPES)
                # Redirect URI'yi SiteSettings'ten al
                try:
                    from ozal_online.models import SiteSettings
                    site_settings = SiteSettings.load()
                    if site_settings.google_oauth_redirect_uri:
                        # OAuth flow için redirect URI ayarla
                        pass
                except:
                    pass
                logger.info("OAuth flow çalıştırılıyor, tarayıcı açılacak...")
                creds = flow.run_local_server(port=0)
                logger.info("OAuth flow tamamlandı, credentials alındı")
            except Exception as e:
                logger.error(f"OAuth flow hatası: {e}", exc_info=True)
                return None
        
        # Token'ı kaydet
        try:
            with open(token_file, 'wb') as token:
                pickle.dump(creds, token)
        except Exception as e:
            logger.error(f"Token kaydedilirken hata: {e}")
    
    return creds


def create_google_meet_link(course_name, course_date=None, course_time=None):
    """
    Google Calendar API kullanarak Google Meet toplantısı oluşturur
    
    Args:
        course_name: Ders adı
        course_date: Ders tarihi (Date object)
        course_time: Ders saati (string)
    
    Returns:
        Google Meet linki (string) veya None
    """
    try:
        logger.info(f"Google Meet linki oluşturuluyor: {course_name}, Tarih: {course_date}, Saat: {course_time}")
        creds = get_google_credentials()
        if not creds:
            logger.warning("Google credentials alınamadı, gerçek Google Meet linki oluşturulamıyor")
            # Gerçek link oluşturulamadı, None döndür
            return {'meet_link': None, 'event_id': None}
        
        logger.info("Google Calendar API servisi oluşturuluyor...")
        service = build('calendar', 'v3', credentials=creds)
        logger.info("Google Calendar API servisi başarıyla oluşturuldu")
        
        # Etkinlik başlangıç ve bitiş zamanı
        from datetime import datetime, timedelta
        if course_date:
            if course_time:
                # Saat bilgisini parse et (örn: "14:00" veya "14:00-16:00")
                try:
                    if '-' in course_time:
                        start_time_str = course_time.split('-')[0].strip()
                    else:
                        start_time_str = course_time.strip()
                    
                    hour, minute = map(int, start_time_str.split(':'))
                    start_datetime = datetime.combine(course_date, datetime.min.time().replace(hour=hour, minute=minute))
                except:
                    start_datetime = datetime.combine(course_date, datetime.min.time().replace(hour=14, minute=0))
            else:
                start_datetime = datetime.combine(course_date, datetime.min.time().replace(hour=14, minute=0))
        else:
            start_datetime = datetime.now() + timedelta(minutes=5)
        
        end_datetime = start_datetime + timedelta(hours=2)  # 2 saatlik ders
        
        # Google Calendar event oluştur
        # Course name'i temizle - özel karakterleri kaldır ve sadece alfanumerik karakterler bırak
        import re
        clean_course_name = re.sub(r'[^a-zA-Z0-9\s-]', '', course_name)
        clean_course_name = clean_course_name.strip()[:50]  # Maksimum 50 karakter
        
        # Eğer course name boşsa veya çok kısaysa varsayılan bir isim kullan
        if not clean_course_name or len(clean_course_name) < 3:
            clean_course_name = "Online Ders"
        
        # RequestId için temiz bir ID oluştur (sadece alfanumerik ve tire)
        request_id = re.sub(r'[^a-zA-Z0-9-]', '-', clean_course_name.lower())
        request_id = re.sub(r'-+', '-', request_id)  # Çoklu tire'leri tek tire yap
        request_id = request_id[:50]  # Maksimum 50 karakter
        request_id = f'meet-{request_id}-{start_datetime.strftime("%Y%m%d%H%M")}'
        
        event = {
            'summary': clean_course_name,
            'description': f'Online Eğitim - {course_name}',
            'start': {
                'dateTime': start_datetime.isoformat(),
                'timeZone': 'Europe/Istanbul',
            },
            'end': {
                'dateTime': end_datetime.isoformat(),
                'timeZone': 'Europe/Istanbul',
            },
            'conferenceData': {
                'createRequest': {
                    'requestId': request_id,
                    'conferenceSolutionKey': {
                        'type': 'hangoutsMeet'
                    }
                }
            },
            'reminders': {
                'useDefault': False,
                'overrides': [
                    {'method': 'email', 'minutes': 24 * 60},
                    {'method': 'popup', 'minutes': 10},
                ],
            },
        }
        
        # Event'i oluştur
        logger.info("Google Calendar event oluşturuluyor...")
        event = service.events().insert(
            calendarId='primary',
            body=event,
            conferenceDataVersion=1
        ).execute()
        logger.info(f"Google Calendar event başarıyla oluşturuldu: {event.get('id')}")
        
        # Google Meet linkini al
        conference_data = event.get('conferenceData', {})
        entry_points = conference_data.get('entryPoints', [])
        
        logger.info(f"Conference data: {conference_data}")
        logger.info(f"Entry points: {entry_points}")
        
        meet_link = None
        if entry_points:
            meet_link = entry_points[0].get('uri')
        
        event_id = event.get('id')
        
        if meet_link:
            logger.info(f"Google Meet linki başarıyla oluşturuldu: {meet_link}, Event ID: {event_id}")
            return {'meet_link': meet_link, 'event_id': event_id}
        else:
            logger.warning(f"Google Meet linki alınamadı. Event: {event.get('id')}, Conference data: {conference_data}")
            return {'meet_link': None, 'event_id': event_id}
            
    except HttpError as error:
        logger.error(f"Google Calendar API hatası: {error}")
        return {'meet_link': None, 'event_id': None}
    except Exception as e:
        logger.error(f"Beklenmeyen hata: {e}")
        return {'meet_link': None, 'event_id': None}


def create_deterministic_meet_link(course_name):
    """
    API kullanılamadığında deterministik (her ders için aynı) bir link oluşturur
    NOT: Bu linkler gerçek Google Meet toplantıları değildir, sadece placeholder'dır.
    Gerçek toplantılar için Google Calendar API kullanılmalıdır.
    Google Meet link formatı: xxx-yyyy-zzz (3 bölüm, her bölüm 3-4 karakter, sadece küçük harf)
    """
    import hashlib
    import string
    import re
    
    # Ders adını temizle - özel karakterleri kaldır
    clean_name = re.sub(r'[^a-zA-Z0-9\s]', '', course_name)
    if not clean_name or len(clean_name) < 3:
        clean_name = "ders"
    
    # Ders adından deterministik bir kod oluştur
    hash_value = hashlib.md5(clean_name.encode('utf-8')).hexdigest()
    
    # Google Meet link formatına uygun kod oluştur (sadece küçük harf)
    # Her bölüm için 3-4 karakter, sadece küçük harf
    valid_chars = string.ascii_lowercase
    
    # Hash'ten karakterleri al ve sadece küçük harfleri kullan
    chars = [c for c in hash_value if c in valid_chars]
    
    # Eğer yeterli karakter yoksa, hash'ten ekle (deterministik olması için)
    while len(chars) < 10:
        idx = len(chars) % len(hash_value)
        char_code = int(hash_value[idx], 16) if hash_value[idx] in '0123456789abcdef' else ord(hash_value[idx]) % 26
        chars.append(valid_chars[char_code % len(valid_chars)])
    
    # 3 bölüm oluştur: 3-4-3 karakter
    part1 = ''.join(chars[0:3])
    part2 = ''.join(chars[3:7])
    part3 = ''.join(chars[7:10])
    
    code = f"{part1}-{part2}-{part3}"
    logger.warning(f"Deterministik (placeholder) Google Meet linki oluşturuldu: {code}. Bu gerçek bir toplantı değildir!")
    return f"https://meet.google.com/{code}"
