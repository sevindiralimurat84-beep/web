# Generated manually for open-ended questions and results_published

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0019_question_type_and_text_answer'),
    ]

    operations = [
        migrations.AddField(
            model_name='examresult',
            name='results_published',
            field=models.BooleanField(
                default=False,
                help_text='Hoca sonuçları yayınladığında True; öğrenci sonucu ancak o zaman görür.',
                verbose_name='Sonuçlar yayınlandı'
            ),
        ),
        migrations.AddField(
            model_name='studentanswer',
            name='points_given',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text='Açık uçlu sorularda hocanın verdiği puan (0 ile soru puanı arası).',
                max_digits=5,
                null=True,
                verbose_name='Verilen puan (açık uçlu)'
            ),
        ),
        migrations.AlterField(
            model_name='studentanswer',
            name='text_answer',
            field=models.TextField(blank=True, verbose_name='Yazılı cevap (boşluk doldurma / açık uçlu)'),
        ),
        migrations.AlterField(
            model_name='question',
            name='question_type',
            field=models.CharField(
                choices=[
                    ('multiple_choice', 'Çoktan seçmeli (şıklı)'),
                    ('true_false', 'Doğru / Yanlış'),
                    ('fill_blank', 'Boşluk doldurma'),
                    ('open_ended', 'Açık uçlu (hoca puanlar)'),
                ],
                default='multiple_choice',
                max_length=20,
                verbose_name='Soru tipi'
            ),
        ),
    ]
