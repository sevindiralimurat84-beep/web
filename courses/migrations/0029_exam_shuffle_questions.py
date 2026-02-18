# Generated manually for shuffle_questions

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0028_assignment_announcement_model'),
    ]

    operations = [
        migrations.AddField(
            model_name='exam',
            name='shuffle_questions',
            field=models.BooleanField(
                default=False,
                help_text='Seçilirse öğrenciler soruları karışık sırada görür.',
                verbose_name='Soruları karıştır'
            ),
        ),
    ]
