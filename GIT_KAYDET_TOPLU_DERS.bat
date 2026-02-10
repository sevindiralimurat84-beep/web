@echo off
REM Sadece TOPLU DERS olusturma ozelligi degisikliklerini Git'e kaydet.
REM index.lock hatasi alirsaniz: Cursor/VS kapati veya .git/index.lock silin.

cd /d "%~dp0"

echo [1/3] Toplu ders dosyalari ekleniyor...
git add courses/forms.py
git add courses/views.py
git add courses/urls.py
git add templates/courses/bulk_course_create.html
git add templates/courses/teacher_panel.html
git add templates/admin/courses/course/
git add TOPLU_DERS_DEGISIKLIKLER.md

echo [2/3] Durum:
git status --short

echo [3/3] Commit...
git commit -m "Toplu ders olusturma: admin ve akademisyen, CSV/Excel"

if %ERRORLEVEL% EQU 0 (
    echo.
    echo *** BASARILI: Toplu ders degisiklikleri commit edildi.
) else (
    echo.
    echo *** HATA: Commit yapilamadi. .git/index.lock varsa silin veya IDE'yi kapatip tekrar deneyin.
)

pause
