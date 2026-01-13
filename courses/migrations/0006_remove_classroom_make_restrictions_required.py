# Generated manually

from django.db import migrations, models


def set_default_restrictions(apps, schema_editor):
    """Mevcut dersler için varsayılan kısıtlama değerleri ata"""
    Course = apps.get_model('courses', 'Course')
    # Mevcut dersler için varsayılan değerler
    Course.objects.filter(allowed_faculty__isnull=True).update(allowed_faculty='OTH')
    Course.objects.filter(allowed_department__isnull=True).update(allowed_department='Diğer')
    Course.objects.filter(allowed_grade__isnull=True).update(allowed_grade=1)


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0005_attendance'),
    ]

    operations = [
        # Önce mevcut NULL değerleri doldur
        migrations.RunPython(set_default_restrictions, migrations.RunPython.noop),
        # classroom alanını kaldır
        migrations.RemoveField(
            model_name='course',
            name='classroom',
        ),
        # Kısıtlamaları zorunlu yap
        migrations.AlterField(
            model_name='course',
            name='allowed_faculty',
            field=models.CharField(
                choices=[('ENG', 'Mühendislik Fakültesi'), ('ECO', 'İktisadi ve İdari Bilimler Fakültesi'), ('HLT', 'Sağlık Bilimleri Fakültesi'), ('OTH', 'Diğer')],
                max_length=8,
                verbose_name='Fakülte'
            ),
        ),
        migrations.AlterField(
            model_name='course',
            name='allowed_department',
            field=models.CharField(
                max_length=128,
                verbose_name='Bölüm'
            ),
        ),
        migrations.AlterField(
            model_name='course',
            name='allowed_grade',
            field=models.PositiveSmallIntegerField(
                verbose_name='Sınıf'
            ),
        ),
    ]

