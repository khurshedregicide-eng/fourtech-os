from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal

class Branch(models.Model):
    name = models.CharField('Название филиала', max_length=120)
    address = models.CharField('Адрес', max_length=255, blank=True)
    is_active = models.BooleanField('Активен', default=True)
    def __str__(self): return self.name

class EmployeeProfile(models.Model):
    ROLE_CHOICES = [('owner','Владелец'),('admin','Администратор'),('manager','Управляющий'),('seller','Продавец'),('warehouse','Кладовщик'),('accountant','Бухгалтер')]
    SCHEDULE_CHOICES = [('5/2','5/2'),('2/5','2/5'),('custom','Индивидуальный')]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='employees')
    branches = models.ManyToManyField(Branch, blank=True, related_name='assigned_employees')
    role = models.CharField('Роль', max_length=20, choices=ROLE_CHOICES, default='seller')
    phone = models.CharField('Телефон', max_length=30, blank=True)
    schedule_type = models.CharField('График', max_length=10, choices=SCHEDULE_CHOICES, default='5/2')
    day_shift = models.BooleanField('Дневная смена', default=True)
    hourly_rate = models.DecimalField('Ставка за час', max_digits=10, decimal_places=2, default=0)
    sales_percent = models.DecimalField('Процент от продаж', max_digits=5, decimal_places=2, default=0)
    is_active = models.BooleanField('Работает', default=True)
    def __str__(self): return self.user.get_full_name() or self.user.username

class Product(models.Model):
    CATEGORY_CHOICES = [('phone','Аксессуары для телефонов'),('car','Автоаксессуары'),('other','Другое')]
    sku = models.CharField('Артикул', max_length=60, unique=True)
    name = models.CharField('Название', max_length=200)
    category = models.CharField('Категория', max_length=20, choices=CATEGORY_CHOICES, default='other')
    price = models.DecimalField('Цена продажи', max_digits=12, decimal_places=2)
    cost_price = models.DecimalField('Себестоимость', max_digits=12, decimal_places=2, default=0)
    is_active = models.BooleanField('Активен', default=True)
    image = models.ImageField('Фото товара', upload_to='products/%Y/%m/', blank=True)
    barcode = models.CharField('Штрихкод', max_length=80, blank=True, unique=True, null=True)
    def __str__(self): return f'{self.name} ({self.sku})'

class Stock(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name='stocks')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='stocks')
    quantity = models.IntegerField('Количество', default=0)
    class Meta: unique_together = ('branch','product')
    def __str__(self): return f'{self.branch}: {self.product} — {self.quantity}'

class Sale(models.Model):
    PAYMENT_CHOICES = [('cash','Наличные'),('card','Карта'),('transfer','Перевод')]
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='sales')
    seller = models.ForeignKey(User, on_delete=models.PROTECT, related_name='sales')
    created_at = models.DateTimeField('Дата и время', default=timezone.now)
    payment_method = models.CharField('Оплата', max_length=20, choices=PAYMENT_CHOICES, default='cash')
    discount = models.DecimalField('Скидка', max_digits=12, decimal_places=2, default=0)
    note = models.TextField('Комментарий', blank=True)
    is_returned = models.BooleanField('Возврат/отмена', default=False)
    @property
    def total(self): return sum((i.quantity * i.unit_price for i in self.items.all()), Decimal('0')) - self.discount
    def __str__(self): return f'Продажа #{self.pk}'

class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField('Количество', default=1)
    unit_price = models.DecimalField('Цена за единицу', max_digits=12, decimal_places=2)
    @property
    def line_total(self): return self.quantity * self.unit_price

class Attendance(models.Model):
    STATUS = [('pending','Ожидает подтверждения'),('approved','Подтверждено'),('rejected','Отклонено')]
    employee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendance_records')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)
    shift_start = models.DateTimeField('Начало смены', default=timezone.now)
    shift_end = models.DateTimeField('Конец смены', null=True, blank=True)
    outfit_photo = models.ImageField('Фото формы', upload_to='outfit/%Y/%m/', blank=True)
    outfit_status = models.CharField('Проверка одежды', max_length=12, choices=STATUS, default='pending')
    manager_comment = models.CharField('Комментарий управляющего', max_length=255, blank=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_attendance')
    def __str__(self): return f'{self.employee} — {self.shift_start:%d.%m.%Y %H:%M}'

class Shift(models.Model):
    SHIFT_CHOICES = [('day','День 09:00–21:00'),('night','Ночь 21:00–09:00')]
    employee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scheduled_shifts')
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE)
    date = models.DateField('Дата начала смены')
    shift_type = models.CharField('Смена', max_length=10, choices=SHIFT_CHOICES)
    note = models.CharField('Примечание', max_length=255, blank=True)
    class Meta: unique_together = ('employee','date','shift_type')
    def __str__(self): return f'{self.employee} — {self.date} — {self.get_shift_type_display()}'

class Expense(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT)
    date = models.DateField(default=timezone.localdate)
    category = models.CharField('Статья расхода', max_length=120)
    amount = models.DecimalField('Сумма', max_digits=12, decimal_places=2)
    comment = models.TextField(blank=True)

class PayrollPayment(models.Model):
    employee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payroll_payments')
    period_start = models.DateField()
    period_end = models.DateField()
    amount = models.DecimalField('Выплачено', max_digits=12, decimal_places=2)
    paid_at = models.DateTimeField(default=timezone.now)
    comment = models.CharField(max_length=255, blank=True)


class ShiftClosing(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ожидает проверки'),
        ('approved', 'Подтверждено'),
        ('rejected', 'Отклонено'),
    ]
    attendance = models.OneToOneField(Attendance, on_delete=models.CASCADE, related_name='closing')
    notebook_photo = models.ImageField('Фото страницы тетради', upload_to='shift_closings/notebooks/%Y/%m/')
    terminal_receipt_photo = models.ImageField('Фото чека терминала', upload_to='shift_closings/receipts/%Y/%m/')
    submitted_at = models.DateTimeField('Отправлено', default=timezone.now)
    status = models.CharField('Статус проверки', max_length=12, choices=STATUS_CHOICES, default='pending')
    comment = models.CharField('Комментарий управляющего', max_length=255, blank=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_shift_closings')
    reviewed_at = models.DateTimeField('Проверено', null=True, blank=True)

    def __str__(self):
        return f'Закрытие смены: {self.attendance.employee} — {self.submitted_at:%d.%m.%Y %H:%M}'


class ReturnRecord(models.Model):
    KIND_CHOICES = [('return', 'Возврат'), ('defect', 'Брак')]
    STATUS_CHOICES = [('pending', 'Ожидает проверки'), ('approved', 'Подтверждено'), ('rejected', 'Отклонено')]
    sale = models.ForeignKey(Sale, on_delete=models.PROTECT, related_name='return_records')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='return_records')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)
    seller = models.ForeignKey(User, on_delete=models.PROTECT, related_name='return_records')
    kind = models.CharField('Тип', max_length=10, choices=KIND_CHOICES)
    quantity = models.PositiveIntegerField('Количество', default=1)
    reason = models.TextField('Причина')
    status = models.CharField('Статус', max_length=12, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(default=timezone.now)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_returns')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    def __str__(self): return f'{self.get_kind_display()} #{self.pk} — {self.product}'

class BonusTier(models.Model):
    """Настраиваемые пороги дневной выручки и проценты бонуса для дня/ночи."""
    amount_from = models.DecimalField('Выручка от, сом', max_digits=12, decimal_places=2)
    amount_to = models.DecimalField('Выручка до, сом (0 = без верхней границы)', max_digits=12, decimal_places=2, default=0)
    morning_percent = models.DecimalField('Бонус утром, %', max_digits=5, decimal_places=2)
    night_percent = models.DecimalField('Бонус ночью, %', max_digits=5, decimal_places=2)
    class Meta: ordering = ['amount_from']
    def __str__(self): return f'{self.amount_from}–{self.amount_to or "∞"}: {self.morning_percent}% / {self.night_percent}%'

class ChatRoom(models.Model):
    ROOM_CHOICES = [('open', 'Общий открытый чат'), ('main', 'Главная группа'), ('branch', 'Группа филиала')]
    name = models.CharField('Название', max_length=120)
    room_type = models.CharField('Тип', max_length=10, choices=ROOM_CHOICES)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, null=True, blank=True, related_name='chat_rooms')
    members = models.ManyToManyField(User, blank=True, related_name='chat_rooms')
    is_active = models.BooleanField(default=True)
    def __str__(self): return self.name

class ChatMessage(models.Model):
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    body = models.TextField('Сообщение', max_length=4000)
    created_at = models.DateTimeField(default=timezone.now)
    class Meta: ordering = ['created_at']
    def __str__(self): return f'{self.author}: {self.body[:40]}'
