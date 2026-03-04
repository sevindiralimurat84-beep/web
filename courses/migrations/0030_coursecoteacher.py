# Generated manually

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('courses', '0029_exam_shuffle_questions'),
    ]

    operations = [
        migrations.CreateModel(
            name='CourseCoTeacher',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('added_at', models.DateTimeField(auto_now_add=True, verbose_name='Eklenme')),
                ('course', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='co_teachers', to='courses.course', verbose_name='Ders')),
                ('user', models.ForeignKey(limit_choices_to={'role': 'teacher'}, on_delete=django.db.models.deletion.CASCADE, related_name='co_taught_courses', to=settings.AUTH_USER_MODEL, verbose_name='Akademisyen')),
            ],
            options={
                'verbose_name': 'Derse Eklenen Akademisyen',
                'verbose_name_plural': 'Derse Eklenen Akademisyenler',
                'ordering': ['added_at'],
                'unique_together': {('course', 'user')},
            },
        ),
        migrations.AddIndex(
            model_name='coursecoteacher',
            index=models.Index(fields=['course'], name='courses_cour_course__idx'),
        ),
        migrations.AddIndex(
            model_name='coursecoteacher',
            index=models.Index(fields=['user'], name='courses_cour_user_id_idx'),
        ),
    ]
