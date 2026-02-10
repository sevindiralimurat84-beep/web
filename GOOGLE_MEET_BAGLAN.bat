@echo off
REM Tek seferlik Google OAuth - tarayicida acilir, Google ile girip izin verin.
echo Sunucu calisiyorsa asagidaki adres tarayicida acilacak.
echo Google hesabinizla giris yapip "Izin ver" deyin; sonra Meet linkleri otomatik calisir.
echo.
start http://localhost:8000/google/oauth/start/
pause
