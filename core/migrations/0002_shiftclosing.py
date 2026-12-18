# Generated for shift closing photo reports.
import django.utils.timezone
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ShiftClosing',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('notebook_photo', models.ImageField(upload_to='shift_closings/notebooks/%Y/%m/', verbose_name='Фото страницы тетради')),
                ('terminal_receipt_photo', models.ImageField(upload_to='shift_closings/receipts/%Y/%m/', verbose_name='Фото чека терминала')),
                ('submitted_at', models.DateTimeField(default=django.utils.timezone.now, verbose_name='Отправлено')),
                ('status', models.CharField(choices=[('pending', 'Ожидает проверки'), ('approved', 'Подтверждено'), ('rejected', 'Отклонено')], default='pending', max_length=12, verbose_name='Статус проверки')),
                ('comment', models.CharField(blank=True, max_length=255, verbose_name='Комментарий управляющего')),
                ('reviewed_at', models.DateTimeField(blank=True, null=True, verbose_name='Проверено')),
                ('attendance', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='closing', to='core.attendance')),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reviewed_shift_closings', to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]
