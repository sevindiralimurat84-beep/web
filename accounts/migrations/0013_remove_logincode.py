# Giriş doğrulama kodu kaldırıldı; sadece kayıt ve şifre sıfırlama kodları kullanılıyor.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0012_performance_indexes'),
    ]

    operations = [
        migrations.DeleteModel(name='LoginCode'),
    ]
