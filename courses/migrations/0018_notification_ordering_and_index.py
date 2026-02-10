# Performans: Notification sıralama ve bileşik indeks (binlerce bildirim)

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0017_exam_allow_going_back'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='notification',
            options={'ordering': ['-created_at'], 'verbose_name': 'Bildirim', 'verbose_name_plural': 'Bildirimler'},
        ),
        migrations.AddIndex(
            model_name='notification',
            index=models.Index(fields=['user', 'is_read', '-created_at'], name='crs_notif_user_read_created_idx'),
        ),
    ]
