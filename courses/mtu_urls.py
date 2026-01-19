# -*- coding: utf-8 -*-
"""
Malatya Turgut Özal Üniversitesi (MTÜ) - Müfredat ve Ders Programı URL'leri
Okul sitesi: ozal.edu.tr (bölüm subdomain'leri)

Her kayıt: (fakülte_kodu, bölüm_adı) -> [{ 'url': '...', 'type': 'mufredat'|'ders_programi' }]
type: mufredat = ders listesi (kod, ad, yarıyıl), ders_programi = gün/saat
"""

# MTÜ bölüm subdomain ve sayfa eşlemesi (araştırılmış sayfalar)
# Format: (faculty_code, department_name): [ {'url': 'https://...', 'type': 'mufredat'|'ders_programi'} ]
MTU_CURRICULUM_URLS = {
    # Mühendislik ve Doğa Bilimleri Fakültesi (ENG)
    ('ENG', 'Yazılım Mühendisliği'): [
        {'url': 'https://yazilimmuh.ozal.edu.tr/page/3500', 'type': 'mufredat'},  # Yeni Müfredat / Ders Listesi
    ],
    ('ENG', 'İnşaat Mühendisliği'): [
        {'url': 'https://insmuh.ozal.edu.tr/page/3737', 'type': 'ders_programi'},  # 2024-2025, 2025-2026 Ders Programı
    ],
    # Bilgisayar Mühendisliği: MTÜ sayfası bulunduğunda buraya eklenebilir.
    # Sosyal ve Beşeri Bilimler Fakültesi (SOC)
    ('SOC', 'Sosyoloji'): [
        {'url': 'https://sosy.ozal.edu.tr/page/1069', 'type': 'ders_programi'},  # 2025-2026 Güz
    ],
    ('SOC', 'Uluslararası Ticaret ve Finansman'): [
        {'url': 'https://utif.ozal.edu.tr/tr/page/4467', 'type': 'mufredat'},  # Müfredat ve Ders İçerikleri
    ],
    ('SOC', 'Uluslararası İşletme Yönetimi'): [
        {'url': 'https://uisl.ozal.edu.tr/page/4501', 'type': 'ders_programi'},  # 2025-2026 Güz PDF/link
    ],
    ('SOC', 'Yeni Medya ve İletişim'): [
        {'url': 'https://ymil.ozal.edu.tr/page/3556', 'type': 'ders_programi'},  # 2024-2025 Bahar, 2025-2026 Güz
    ],
    # Ziraat Fakültesi (AGR) - Biyosistem Mühendisliği (formda yok ama URL var), formda Tarım Ekonomisi vb. var
    ('AGR', 'Biyosistem Mühendisliği'): [
        {'url': 'https://biyosistemmuh.ozal.edu.tr/page/2815', 'type': 'mufredat'},  # 2024 Müfredat
    ],
    # Tıp Fakültesi (MED)
    ('MED', 'Tıp'): [
        {'url': 'https://tipfakultesi.ozal.edu.tr/page/9325', 'type': 'ders_programi'},  # 2025-2026 dönemlik
    ],
}

# Tüm bölümler için fallback: merkezi müfredat sayfası (varsa)
MTU_BASE_DOMAIN = 'ozal.edu.tr'


def get_urls_for_department(faculty_code: str, department: str):
    """Verilen fakülte ve bölüm için MTÜ URL listesini döndürür."""
    key = (faculty_code, department)
    return MTU_CURRICULUM_URLS.get(key, [])

