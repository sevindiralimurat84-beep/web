# Performans: role ve doğrulama kodları indeksleri (onbinlerce kullanıcı / binlerce kod)

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0011_alter_studentprofile_faculty_alter_user_role'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='user',
            index=models.Index(fields=['role'], name='acc_user_role_idx'),
        ),
        migrations.AddIndex(
            model_name='passwordresetcode',
            index=models.Index(fields=['expires_at', 'is_used'], name='acc_reset_exp_used_idx'),
        ),
        migrations.AddIndex(
            model_name='logincode',
            index=models.Index(fields=['expires_at', 'is_used'], name='acc_login_exp_used_idx'),
        ),
        migrations.AddIndex(
            model_name='registercode',
            index=models.Index(fields=['expires_at', 'is_used'], name='acc_reg_exp_used_idx'),
        ),
    ]
