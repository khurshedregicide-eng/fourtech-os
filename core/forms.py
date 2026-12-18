from django import forms
from django.contrib.auth.models import User
from .models import Sale, SaleItem, Product, Branch, Attendance, EmployeeProfile, Expense, Shift, ShiftClosing

class SaleForm(forms.Form):
    branch = forms.ModelChoiceField(queryset=Branch.objects.filter(is_active=True), label='Филиал')
    product = forms.ModelChoiceField(queryset=Product.objects.filter(is_active=True), label='Товар')
    quantity = forms.IntegerField(min_value=1, initial=1, label='Количество')
    unit_price = forms.DecimalField(min_value=0, decimal_places=2, max_digits=12, label='Цена за единицу')
    payment_method = forms.ChoiceField(choices=Sale.PAYMENT_CHOICES, label='Способ оплаты')
    discount = forms.DecimalField(min_value=0, required=False, initial=0, decimal_places=2, max_digits=12, label='Скидка')

class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ['branch','outfit_photo']
        labels = {'branch':'Филиал','outfit_photo':'Фото одежды (белый верх, чёрный низ)'}

class EmployeeForm(forms.ModelForm):
    first_name = forms.CharField(label='Имя')
    last_name = forms.CharField(label='Фамилия')
    username = forms.CharField(label='Логин')
    password = forms.CharField(label='Пароль', widget=forms.PasswordInput)
    class Meta:
        model = EmployeeProfile
        fields = ['branch','branches','role','phone','schedule_type','day_shift','hourly_rate','sales_percent','is_active']

class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['branch','date','category','amount','comment']
        widgets = {'date':forms.DateInput(attrs={'type':'date'})}

class ShiftForm(forms.ModelForm):
    class Meta:
        model = Shift
        fields = ['employee','branch','date','shift_type','note']
        widgets = {'date':forms.DateInput(attrs={'type':'date'})}


class ShiftClosingForm(forms.ModelForm):
    class Meta:
        model = ShiftClosing
        fields = ['notebook_photo', 'terminal_receipt_photo']
        labels = {
            'notebook_photo': 'Фото тетради с итогами смены',
            'terminal_receipt_photo': 'Фото чека терминала',
        }
        widgets = {
            'notebook_photo': forms.ClearableFileInput(attrs={'accept': 'image/*', 'capture': 'environment'}),
            'terminal_receipt_photo': forms.ClearableFileInput(attrs={'accept': 'image/*', 'capture': 'environment'}),
        }

class ReturnRecordForm(forms.ModelForm):
    class Meta:
        from .models import ReturnRecord
        model = ReturnRecord
        fields = ['sale', 'product', 'kind', 'quantity', 'reason']
        labels = {'sale':'Продажа / чек', 'product':'Товар', 'kind':'Операция', 'quantity':'Количество', 'reason':'Причина'}

class ChatMessageForm(forms.ModelForm):
    class Meta:
        from .models import ChatMessage
        model = ChatMessage
        fields = ['body']
        widgets = {'body': forms.Textarea(attrs={'rows':2, 'placeholder':'Напишите сообщение...'})}
