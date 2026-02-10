# -*- coding: utf-8 -*-
"""
OBS Bologna Bilgi Paketi - Müfredat URL yapılandırması
Site: https://obs.ozal.edu.tr/oibs/bologna/index.aspx

Seçilen bölüm ve sınıfa göre müfredat derslerinin bu sitedeki verilerle
senkronize edilmesi için kullanılır. Her (fakülte, bölüm) için OBS'deki
müfredat sayfası URL'si eklenir.

Format: (faculty_code, department_name): [ {'url': 'https://...', 'type': 'mufredat'} ]
type 'mufredat' = sayfada tablo ile Ders Kodu, Ders Adı, Yarıyıl bilgisi beklenir.
"""
OBS_BOLOGNA_BASE = 'https://obs.ozal.edu.tr/oibs/bologna/index.aspx'

# (fakülte_kodu, bölüm_adı) -> müfredat sayfası URL listesi
# Nasıl eklenir: https://obs.ozal.edu.tr/oibs/bologna/index.aspx adresine gidin,
# Akademik Birimler -> Lisans/Ön Lisans -> ilgili programı seçin, müfredat/ders listesi
# sayfasını açıp adres çubuğundaki URL'yi kopyalayıp aşağıya ekleyin.
# Sayfada "Ders Kodu", "Ders Adı", "Yarıyıl" sütunları içeren tablo olmalı.
OBS_CURRICULUM_URLS = {
    # Örnek (OBS'deki gerçek müfredat sayfası URL'leri eklenecek):
    # ('ENG', 'Bilgisayar Mühendisliği'): [
    #     {'url': 'https://obs.ozal.edu.tr/oibs/bologna/...', 'type': 'mufredat'},
    # ],
}


def get_obs_urls_for_department(faculty_code: str, department: str):
    """Verilen fakülte ve bölüm için OBS müfredat URL listesini döndürür."""
    key = (faculty_code, department)
    return OBS_CURRICULUM_URLS.get(key, [])
