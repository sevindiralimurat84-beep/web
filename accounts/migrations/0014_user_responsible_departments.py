# Akademisyen sorumlu bölümleri (yönetici atar; boş = tüm bölümler)

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0013_remove_logincode'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='responsible_departments',
            field=models.JSONField(
                blank=True,
                default=list,
                help_text='Akademisyen sadece bu bölümlerde ders açar ve ödev verir. Boş bırakılırsa tüm bölümler kabul edilir.',
                verbose_name='Sorumlu bölümler'
            ),
        ),
    ]
