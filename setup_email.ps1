# E-posta Ayarları Kurulum Scripti
# Bu script'i çalıştırmadan önce kendi e-posta bilgilerinizi girin

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "E-posta Ayarları Yapılandırma" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# E-posta adresini al
$email = Read-Host "E-posta adresinizi girin (örn: your_email@gmail.com)"
$password = Read-Host "Uygulama şifrenizi girin (16 haneli Gmail uygulama şifresi)" -AsSecureString

# SecureString'den düz metne çevir
$BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($password)
$plainPassword = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)

# Environment variable'ları ayarla
$env:EMAIL_HOST_USER = $email
$env:EMAIL_HOST_PASSWORD = $plainPassword

Write-Host ""
Write-Host "✓ E-posta ayarları yapılandırıldı!" -ForegroundColor Green
Write-Host ""
Write-Host "Şimdi Django sunucusunu başlatabilirsiniz:" -ForegroundColor Yellow
Write-Host "  python manage.py runserver" -ForegroundColor White
Write-Host ""
Write-Host "Not: Bu ayarlar sadece bu PowerShell oturumu için geçerlidir." -ForegroundColor Gray
Write-Host "Kalıcı yapmak için EMAIL_SETUP.md dosyasına bakın." -ForegroundColor Gray
Write-Host ""

































