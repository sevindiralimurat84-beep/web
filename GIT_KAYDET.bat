@echo off
REM Tüm proje degisikliklerini Git'e kaydet (veri kaybi olmasin)
REM Cursor/VS kapali iken veya baska bir terminalde calistirin.

cd /d "%~dp0"

echo [1/3] Degisiklikler ekleniyor...
git add .gitignore
git add accounts/
git add courses/
git add ozal_online/
git add templates/
git add static/
git add *.md setup_email.bat setup_email.ps1 2>nul

echo [2/3] Durum:
git status --short

echo [3/3] Commit (mesaj: Tum degisiklikler - veri kaybi yok)...
git commit -m "Tum degisiklikler: kayit akisi, sinav tablolari, log iyilestirme, materyal binary, migration"

if %ERRORLEVEL% EQU 0 (
    echo.
    echo *** BASARILI: Degisiklikler commit edildi.
) else (
    echo.
    echo *** HATA: Commit yapilamadi. index.lock varsa silin veya IDE'yi kapatip tekrar deneyin.
)

pause
