# Ödev materyali indirenler logu (akademisyen görüntülesin / Word indirsin)

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0026_course_target_departments_grades'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='AssignmentMaterialDownload',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('downloaded_at', models.DateTimeField(auto_now_add=True, verbose_name='İndirme tarihi')),
                ('ip_address', models.CharField(blank=True, max_length=45, verbose_name='IP adresi')),
                ('user_agent', models.CharField(blank=True, max_length=500, verbose_name='Tarayıcı/Cihaz')),
                ('material', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='download_logs', to='courses.assignmentmaterial', verbose_name='Materyal')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='assignment_material_downloads', to=settings.AUTH_USER_MODEL, verbose_name='İndiren')),
            ],
            options={
                'verbose_name': 'Ödev materyali indirme kaydı',
                'verbose_name_plural': 'Ödev materyali indirme kayıtları',
                'ordering': ['-downloaded_at'],
            },
        ),
        migrations.AddIndex(
            model_name='assignmentmaterialdownload',
            index=models.Index(fields=['material'], name='courses_ass_materia_idx'),
        ),
        migrations.AddIndex(
            model_name='assignmentmaterialdownload',
            index=models.Index(fields=['user', 'material'], name='courses_ass_user_ma_idx'),
        ),
    ]
