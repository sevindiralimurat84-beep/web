@echo off
REM Ders saati + cakisma + toplu ders degisikliklerini Git'e kaydet (veri kaybi olmasin).
REM index.lock hatasi alirsaniz: Cursor/VS kapatin veya .git/index.lock silin.

cd /d "%~dp0"

echo [1/3] Dosyalar ekleniyor...
git add courses/forms.py
git add courses/views.py
git add courses/urls.py
git add courses/templatetags/date_filters.py
git add templates/courses/bulk_course_create.html
git add templates/courses/teacher_panel.html
git add templates/admin/courses/course/
git add TOPLU_DERS_DEGISIKLIKLER.md
git add GIT_KAYDET_TOPLU_DERS.bat

echo [2/3] Durum:
git status --short

echo [3/3] Commit...
git commit -m "Toplu ders, ders saati gelince baslat, cakisma uyarisi; veri kaybi yok"

if %ERRORLEVEL% EQU 0 (
    echo.
    echo *** BASARILI: Degisiklikler commit edildi.
) else (
    echo.
    echo *** HATA: Commit yapilamadi. .git/index.lock varsa silin veya IDE'yi kapatip tekrar deneyin.
)

pause
