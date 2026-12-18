from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import Branch, EmployeeProfile, Product, Stock

class Command(BaseCommand):
    help = 'Создаёт демонстрационные филиал, пользователей, товары и остатки.'
    def handle(self, *args, **options):
        branch, _ = Branch.objects.get_or_create(name='Демо-филиал №1', defaults={'address':'Бишкек'})
        demo_users = [
            ('owner','Владелец','Системы','owner','5/2',True,0),
            ('manager','Управляющий','Филиала','manager','5/2',True,0),
            ('seller1','Али','Продавец','seller','5/2',True,5),
            ('seller2','Бек','Продавец','seller','5/2',False,5),
        ]
        for username, first, last, role, schedule, day, percent in demo_users:
            user, created = User.objects.get_or_create(username=username, defaults={'first_name':first,'last_name':last,'is_staff':role in ['owner','manager']})
            if created: user.set_password('FOURTECHOS123!')
            user.is_staff = role in ['owner', 'manager']
            user.is_superuser = role == 'owner'
            user.save()
            EmployeeProfile.objects.update_or_create(user=user, defaults={'branch':branch,'role':role,'schedule_type':schedule,'day_shift':day,'sales_percent':percent,'is_active':True})
        products = [('CASE-15','Чехол iPhone 15','phone',500,250,35),('CABLE-C','Кабель Type-C','phone',300,120,40),('CAR-HOLD','Автомобильный держатель','car',450,200,20)]
        for sku,name,category,price,cost,qty in products:
            product,_=Product.objects.get_or_create(sku=sku,defaults={'name':name,'category':category,'price':price,'cost_price':cost})
            Stock.objects.update_or_create(branch=branch,product=product,defaults={'quantity':qty})
        self.stdout.write(self.style.SUCCESS('Демо-данные готовы. Пароль новых пользователей: FOURTECHOS123!'))
