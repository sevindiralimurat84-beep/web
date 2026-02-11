# Generated manually for log screen (IP, user_agent)

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0022_recording_and_material_download_logs'),
    ]

    operations = [
        migrations.AddField(
            model_name='coursematerialdownload',
            name='ip_address',
            field=models.CharField(blank=True, max_length=45, verbose_name='IP adresi'),
        ),
        migrations.AddField(
            model_name='coursematerialdownload',
            name='user_agent',
            field=models.CharField(blank=True, max_length=500, verbose_name='Tarayıcı/Cihaz'),
        ),
    ]
