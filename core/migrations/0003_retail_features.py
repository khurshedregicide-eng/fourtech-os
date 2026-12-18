import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('core', '0002_shiftclosing'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    def create_default_rooms(apps, schema_editor):
        ChatRoom = apps.get_model('core', 'ChatRoom')
        ChatRoom.objects.get_or_create(room_type='open', branch=None, defaults={'name':'Общий открытый чат'})
        ChatRoom.objects.get_or_create(room_type='main', branch=None, defaults={'name':'Главная группа'})
        Branch = apps.get_model('core', 'Branch')
        for branch in Branch.objects.all():
            ChatRoom.objects.get_or_create(room_type='branch', branch=branch, defaults={'name': f'Филиал: {branch.name}'})
        BonusTier = apps.get_model('core', 'BonusTier')
        BonusTier.objects.get_or_create(amount_from=2000, amount_to=4000, defaults={'morning_percent':5, 'night_percent':6})
        BonusTier.objects.get_or_create(amount_from=4000, amount_to=6000, defaults={'morning_percent':6, 'night_percent':7})

    operations = [
        migrations.AddField(model_name='product', name='image', field=models.ImageField(blank=True, upload_to='products/%Y/%m/', verbose_name='Фото товара')),
        migrations.AddField(model_name='product', name='barcode', field=models.CharField(blank=True, max_length=80, null=True, unique=True, verbose_name='Штрихкод')),
        migrations.AddField(model_name='employeeprofile', name='branches', field=models.ManyToManyField(blank=True, related_name='assigned_employees', to='core.branch')),
        migrations.CreateModel(name='BonusTier', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('amount_from', models.DecimalField(decimal_places=2, max_digits=12, verbose_name='Выручка от, сом')),
            ('amount_to', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Выручка до, сом (0 = без верхней границы)')),
            ('morning_percent', models.DecimalField(decimal_places=2, max_digits=5, verbose_name='Бонус утром, %')),
            ('night_percent', models.DecimalField(decimal_places=2, max_digits=5, verbose_name='Бонус ночью, %')),
        ], options={'ordering':['amount_from']}),
        migrations.CreateModel(name='ChatRoom', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('name', models.CharField(max_length=120, verbose_name='Название')),
            ('room_type', models.CharField(choices=[('open','Общий открытый чат'),('main','Главная группа'),('branch','Группа филиала')], max_length=10, verbose_name='Тип')),
            ('is_active', models.BooleanField(default=True)),
            ('branch', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='chat_rooms', to='core.branch')),
            ('members', models.ManyToManyField(blank=True, related_name='chat_rooms', to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name='ChatMessage', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('body', models.TextField(max_length=4000, verbose_name='Сообщение')),
            ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
            ('author', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ('room', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='messages', to='core.chatroom')),
        ], options={'ordering':['created_at']}),
        migrations.CreateModel(name='ReturnRecord', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('kind', models.CharField(choices=[('return','Возврат'),('defect','Брак')], max_length=10, verbose_name='Тип')),
            ('quantity', models.PositiveIntegerField(default=1, verbose_name='Количество')),
            ('reason', models.TextField(verbose_name='Причина')),
            ('status', models.CharField(choices=[('pending','Ожидает проверки'),('approved','Подтверждено'),('rejected','Отклонено')], default='pending', max_length=12, verbose_name='Статус')),
            ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
            ('reviewed_at', models.DateTimeField(blank=True, null=True)),
            ('branch', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='core.branch')),
            ('product', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='return_records', to='core.product')),
            ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reviewed_returns', to=settings.AUTH_USER_MODEL)),
            ('sale', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='return_records', to='core.sale')),
            ('seller', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='return_records', to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.RunPython(create_default_rooms, migrations.RunPython.noop),
    ]
