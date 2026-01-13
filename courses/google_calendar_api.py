"""
Google Calendar API ile gerçek Google Meet toplantıları oluşturma

Kullanım için gerekli adımlar:
1. pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib
2. Google Cloud Console'da proje oluştur
3. Google Calendar API'yi etkinleştir
4. OAuth 2.0 credentials oluştur (credentials.json)
5. Token dosyasını oluştur (token.json)
"""

from django.conf import settings
from datetime import datetime, timedelta
import os


def create_meet_via_calendar_api(course, teacher_email):
    """
    Google Calendar API kullanarak gerçek bir Google Meet toplantısı oluştur
    
    Bu fonksiyon OAuth 2.0 gerektirir ve teacher_email ile giriş yapılmış olmalıdır
    """
    try:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import Flow
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError
        from google.auth.transport.requests import Request
        import pickle
        
        SCOPES = ['https://www.googleapis.com/auth/calendar']
        CREDENTIALS_FILE = os.path.join(settings.BASE_DIR, 'credentials.json')
        TOKEN_FILE = os.path.join(settings.BASE_DIR, 'token.pickle')
        
        # Credentials dosyası yoksa basit çözüm kullan
        if not os.path.exists(CREDENTIALS_FILE):
            return None
        
        creds = None
        # Token dosyası varsa yükle
        if os.path.exists(TOKEN_FILE):
            with open(TOKEN_FILE, 'rb') as token:
                creds = pickle.load(token)
        
        # Token geçersizse yenile
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                # OAuth flow başlat (ilk kullanım için)
                flow = Flow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Token'ı kaydet
            with open(TOKEN_FILE, 'wb') as token:
                pickle.dump(creds, token)
        
        # Calendar service oluştur
        service = build('calendar', 'v3', credentials=creds)
        
        # Ders tarihi ve saatini parse et
        start_time = datetime.now()
        if course.course_date:
            start_time = datetime.combine(course.course_date, datetime.min.time())
            if course.schedule:
                from courses.views import parse_schedule_time
                course_time = parse_schedule_time(course.schedule)
                if course_time:
                    start_time = datetime.combine(course.course_date, course_time)
        
        end_time = start_time + timedelta(hours=2)  # Varsayılan 2 saat
        
        # Etkinlik oluştur
        event = {
            'summary': course.name,
            'description': f'Ders: {course.name}\nDers Kodu: {course.code}',
            'start': {
                'dateTime': start_time.isoformat(),
                'timeZone': 'Europe/Istanbul',
            },
            'end': {
                'dateTime': end_time.isoformat(),
                'timeZone': 'Europe/Istanbul',
            },
            'conferenceData': {
                'createRequest': {
                    'requestId': f'meet-{course.id}-{course.code}',
                    'conferenceSolutionKey': {'type': 'hangoutsMeet'}
                }
            },
        }
        
        # Etkinliği oluştur
        event = service.events().insert(
            calendarId='primary',
            body=event,
            conferenceDataVersion=1
        ).execute()
        
        # Google Meet linkini al
        meet_link = event['conferenceData']['entryPoints'][0]['uri']
        return meet_link
        
    except ImportError:
        # Google API kütüphaneleri yüklü değilse
        return None
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f'Google Calendar API hatası: {str(e)}')
        return None



