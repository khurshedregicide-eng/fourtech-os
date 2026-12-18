from datetime import date, timedelta
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Prefetch
from django.db.models import Sum, Count
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from .models import Branch, EmployeeProfile, Product, Stock, Sale, SaleItem, Attendance, Shift, Expense, PayrollPayment, ShiftClosing
from .forms import SaleForm, AttendanceForm, EmployeeForm, ExpenseForm, ShiftForm, ShiftClosingForm

def profile(user):
    return getattr(user, 'profile', None)
def is_manager(user):
    p=profile(user)
    return user.is_superuser or (p and p.role in ['owner','admin','manager','accountant','warehouse'])
def visible_sales(user):
    qs=Sale.objects.select_related('seller','branch').prefetch_related('items__product').filter(is_returned=False)
    p=profile(user)
    if user.is_superuser or (p and p.role in ['owner','admin','accountant']): return qs
    if p and p.role in ['manager','warehouse'] and p.branch_id: return qs.filter(branch=p.branch)
    return qs.filter(seller=user)
def date_range(request):
    today=timezone.localdate(); start=request.GET.get('start'); end=request.GET.get('end'); period=request.GET.get('period','week')
    try:
        if start and end: return date.fromisoformat(start),date.fromisoformat(end)
    except ValueError: pass
    if period=='today': return today,today
    if period=='month': return today.replace(day=1),today
    if period=='week': return today-timedelta(days=today.weekday()),today
    return today-timedelta(days=6),today

@login_required
def dashboard(request):
    start,end=date_range(request); sales=visible_sales(request.user).filter(created_at__date__gte=start,created_at__date__lte=end)
    total=Decimal('0'); count=sales.count()
    for s in sales: total += s.total
    branches=Branch.objects.filter(is_active=True)
    context={'start':start,'end':end,'total':total,'count':count,'average':(total/count if count else 0),'branches':branches,'employees':EmployeeProfile.objects.filter(is_active=True).count(),'low_stock':Stock.objects.filter(quantity__lte=5).select_related('branch','product')[:8] if is_manager(request.user) else []}
    return render(request,'core/dashboard.html',context)

@login_required
def sales_list(request):
    start,end=date_range(request); sales=visible_sales(request.user).filter(created_at__date__gte=start,created_at__date__lte=end).order_by('-created_at')
    total=sum((s.total for s in sales),Decimal('0'))
    return render(request,'core/sales.html',{'sales':sales,'total':total,'start':start,'end':end})

@login_required
def sale_create(request):
    if request.method=='POST':
        form=SaleForm(request.POST)
        if form.is_valid():
            data=form.cleaned_data; p=profile(request.user)
            if p and p.role=='seller' and p.branch_id and data['branch'].id != p.branch_id:
                messages.error(request,'Вы можете оформлять продажи только своего филиала.')
            else:
                with transaction.atomic():
                    sale=Sale.objects.create(branch=data['branch'],seller=request.user,payment_method=data['payment_method'],discount=data.get('discount') or 0)
                    SaleItem.objects.create(sale=sale,product=data['product'],quantity=data['quantity'],unit_price=data['unit_price'])
                    stock,created=Stock.objects.get_or_create(branch=data['branch'],product=data['product'],defaults={'quantity':0})
                    stock.quantity-=data['quantity']; stock.save()
                messages.success(request,f'Продажа #{sale.pk} сохранена. Сумма: {sale.total} сом.')
                return redirect('sales')
    else:
        form=SaleForm()
        p=profile(request.user)
        if p and p.role=='seller' and p.branch_id: form.fields['branch'].initial=p.branch_id
    return render(request,'core/form.html',{'form':form,'title':'Новая продажа'})

@login_required
def employees(request):
    if not is_manager(request.user): return redirect('dashboard')
    qs=User.objects.filter(profile__is_active=True).select_related('profile','profile__branch').order_by('last_name','first_name')
    return render(request,'core/employees.html',{'employees':qs})

@login_required
def employee_report(request, user_id=None):
    if not is_manager(request.user) and user_id not in (None,request.user.id): return redirect('dashboard')
    employee=get_object_or_404(User,pk=user_id) if user_id else request.user
    start,end=date_range(request)
    sales=Sale.objects.filter(seller=employee,is_returned=False,created_at__date__gte=start,created_at__date__lte=end).prefetch_related('items__product').order_by('-created_at')
    total=Decimal('0'); units=0
    for s in sales:
        total+=s.total
        units+=sum(i.quantity for i in s.items.all())
    prof=profile(employee); percent=(prof.sales_percent if prof else Decimal('0'))
    earned=(total*percent/Decimal('100'))
    # Дополнительный бонус рассчитывается отдельно по дневной выручке и типу смены.
    bonus_total=Decimal('0'); bonus_rows=[]
    tiers=list(BonusTier.objects.all())
    daily={}
    for sale in sales:
        day=timezone.localtime(sale.created_at).date()
        daily[day]=daily.get(day,Decimal('0'))+sale.total
    for day, day_total in daily.items():
        shift=Shift.objects.filter(employee=employee,date=day).first()
        is_night=(shift.shift_type=='night') if shift else not (profile(employee).day_shift if profile(employee) else True)
        tier=next((t for t in tiers if day_total>=t.amount_from and (not t.amount_to or day_total<t.amount_to)),None)
        rate=(tier.night_percent if is_night else tier.morning_percent) if tier else Decimal('0')
        amount=day_total*rate/Decimal('100'); bonus_total+=amount
        bonus_rows.append({'date':day,'turnover':day_total,'rate':rate,'amount':amount,'shift':'Ночь' if is_night else 'Утро'})
    earned += bonus_total
    paid=PayrollPayment.objects.filter(employee=employee,period_start__gte=start,period_end__lte=end).aggregate(v=Sum('amount'))['v'] or Decimal('0')
    return render(request,'core/employee_report.html',{'employee':employee,'sales':sales,'start':start,'end':end,'total':total,'units':units,'count':sales.count(),'average':total/sales.count() if sales.count() else 0,'percent':percent,'bonus_total':bonus_total,'bonus_rows':bonus_rows,'earned':earned,'paid':paid,'balance':earned-paid})

@login_required
def attendance_create(request):
    if request.method=='POST':
        form=AttendanceForm(request.POST,request.FILES)
        if form.is_valid():
            item=form.save(commit=False); item.employee=request.user; item.save(); messages.success(request,'Фото отправлено управляющему на проверку.'); return redirect('dashboard')
    else: form=AttendanceForm()
    p=profile(request.user)
    if p and p.branch_id: form.fields['branch'].initial=p.branch_id
    return render(request,'core/form.html',{'form':form,'title':'Выход на смену и фото формы'})

@login_required
def attendance_list(request):
    if not is_manager(request.user): return redirect('dashboard')
    records=Attendance.objects.select_related('employee','branch').order_by('-shift_start')[:100]
    return render(request,'core/attendance.html',{'records':records})

@login_required
def attendance_review(request, pk, status):
    if not is_manager(request.user) or status not in ['approved','rejected']: return redirect('dashboard')
    item=get_object_or_404(Attendance,pk=pk); item.outfit_status=status; item.approved_by=request.user; item.manager_comment=request.POST.get('comment',''); item.save(); messages.success(request,'Результат проверки сохранён.'); return redirect('attendance_list')

@login_required
def stock_list(request):
    if not is_manager(request.user): return redirect('dashboard')
    p=profile(request.user); qs=Stock.objects.select_related('branch','product').order_by('branch__name','product__name')
    if p and p.role in ['manager','warehouse'] and p.branch_id: qs=qs.filter(branch=p.branch)
    return render(request,'core/stock.html',{'stocks':qs})

@login_required
def schedule(request):
    start=timezone.localdate()-timedelta(days=timezone.localdate().weekday())
    shifts=Shift.objects.filter(date__range=[start,start+timedelta(days=6)]).select_related('employee','branch').order_by('date','shift_type')
    if not is_manager(request.user): shifts=shifts.filter(employee=request.user)
    return render(request,'core/schedule.html',{'shifts':shifts,'start':start})

@login_required
def shift_create(request):
    if not is_manager(request.user): return redirect('dashboard')
    if request.method=='POST':
        form=ShiftForm(request.POST)
        if form.is_valid(): form.save(); messages.success(request,'Смена добавлена.'); return redirect('schedule')
    else: form=ShiftForm()
    return render(request,'core/form.html',{'form':form,'title':'Добавить смену'})

@login_required
def expense_create(request):
    if not is_manager(request.user): return redirect('dashboard')
    if request.method=='POST':
        form=ExpenseForm(request.POST)
        if form.is_valid(): item=form.save(commit=False); item.created_by=request.user; item.save(); messages.success(request,'Расход сохранён.'); return redirect('dashboard')
    else: form=ExpenseForm()
    return render(request,'core/form.html',{'form':form,'title':'Добавить расход'})


@login_required
def shift_closing_create(request):
    """Продавец прикладывает фото тетради и терминального чека при закрытии смены."""
    attendance = Attendance.objects.filter(employee=request.user, shift_end__isnull=True).order_by('-shift_start').first()
    rejected_closing = None
    if attendance is None:
        rejected_closing = ShiftClosing.objects.filter(attendance__employee=request.user, status='rejected').select_related('attendance').order_by('-submitted_at').first()
        if rejected_closing is None:
            messages.error(request, 'Не найдена открытая смена. Сначала отметь выход на смену и отправь фото формы.')
            return redirect('attendance_create')
        attendance = rejected_closing.attendance
    existing_closing = ShiftClosing.objects.filter(attendance=attendance).first()
    if existing_closing and existing_closing.status != 'rejected':
        messages.info(request, 'Отчёт по этой смене уже отправлен.')
        return redirect('shift_closing_list')
    if request.method == 'POST':
        form = ShiftClosingForm(request.POST, request.FILES, instance=existing_closing)
        if form.is_valid():
            closing = form.save(commit=False)
            closing.attendance = attendance
            closing.status = 'pending'
            closing.comment = ''
            closing.reviewed_by = None
            closing.reviewed_at = None
            closing.submitted_at = timezone.now()
            closing.save()
            if attendance.shift_end is None:
                attendance.shift_end = timezone.now()
                attendance.save(update_fields=['shift_end'])
            messages.success(request, 'Фото тетради и чек терминала отправлены. Смена закрыта и ожидает проверки.')
            return redirect('shift_closing_list')
    else:
        form = ShiftClosingForm(instance=existing_closing)
    return render(request, 'core/form.html', {'form': form, 'title': 'Закрытие смены — фото тетради и чека терминала', 'submit_label': 'Отправить отчёт и закрыть смену'})

@login_required
def shift_closing_list(request):
    qs = ShiftClosing.objects.select_related('attendance__employee', 'attendance__branch', 'reviewed_by').order_by('-submitted_at')
    p = profile(request.user)
    if not is_manager(request.user):
        qs = qs.filter(attendance__employee=request.user)
    elif p and p.role in ['manager', 'warehouse'] and p.branch_id:
        qs = qs.filter(attendance__branch=p.branch)
    return render(request, 'core/shift_closings.html', {'closings': qs[:150], 'can_review': is_manager(request.user)})

@login_required
def shift_closing_review(request, pk, status):
    if request.method != 'POST' or not is_manager(request.user) or status not in ['approved', 'rejected']:
        return redirect('shift_closing_list')
    item = get_object_or_404(ShiftClosing.objects.select_related('attendance'), pk=pk)
    p = profile(request.user)
    if p and p.role in ['manager', 'warehouse'] and p.branch_id and item.attendance.branch_id != p.branch_id:
        messages.error(request, 'Нельзя проверять закрытие смены другого филиала.')
        return redirect('shift_closing_list')
    item.status = status
    item.comment = request.POST.get('comment', '').strip()[:255]
    item.reviewed_by = request.user
    item.reviewed_at = timezone.now()
    item.save(update_fields=['status', 'comment', 'reviewed_by', 'reviewed_at'])
    messages.success(request, 'Проверка закрытия смены сохранена.')
    return redirect('shift_closing_list')

# Дополнительные рабочие процессы FOURTECH OS
from django.db.models import Q
from django.http import JsonResponse
from .models import ReturnRecord, BonusTier, ChatRoom, ChatMessage
from .forms import ReturnRecordForm, ChatMessageForm

@login_required
def sell_catalog(request):
    """Каталог для быстрой продажи: поиск по названию, артикулу или штрихкоду."""
    p = profile(request.user)
    branch_id = request.session.get('active_branch_id') or (p.branch_id if p else None)
    if request.method == 'POST':
        product = get_object_or_404(Product, pk=request.POST.get('product_id'), is_active=True)
        try:
            quantity = max(1, int(request.POST.get('quantity', 1)))
            price = Decimal(request.POST.get('unit_price') or product.price)
        except Exception:
            messages.error(request, 'Проверьте количество и цену.')
            return redirect('sell_catalog')
        if not branch_id:
            messages.error(request, 'Сначала выберите филиал в верхней панели.')
            return redirect('sell_catalog')
        if p and p.role == 'seller' and branch_id != p.branch_id and not p.branches.filter(pk=branch_id).exists():
            messages.error(request, 'Вы не подключены к этому филиалу.')
            return redirect('sell_catalog')
        with transaction.atomic():
            stock, _ = Stock.objects.select_for_update().get_or_create(branch_id=branch_id, product=product, defaults={'quantity':0})
            if stock.quantity < quantity:
                messages.error(request, f'Недостаточно остатка. На складе: {stock.quantity}.')
                return redirect('sell_catalog')
            sale = Sale.objects.create(branch_id=branch_id, seller=request.user, payment_method=request.POST.get('payment_method','cash'))
            SaleItem.objects.create(sale=sale, product=product, quantity=quantity, unit_price=price)
            stock.quantity -= quantity
            stock.save(update_fields=['quantity'])
        messages.success(request, f'Продажа #{sale.pk} оформлена на {sale.total} сом.')
        return redirect('sell_catalog')
    q = request.GET.get('q','').strip()
    products = Product.objects.filter(is_active=True).prefetch_related(Prefetch('stocks', queryset=Stock.objects.filter(branch_id=branch_id) if branch_id else Stock.objects.none(), to_attr='active_stocks'))
    if q:
        products = products.filter(Q(name__icontains=q)|Q(sku__icontains=q)|Q(barcode__icontains=q))
    stocks = {x.product_id:x.quantity for x in Stock.objects.filter(branch_id=branch_id)} if branch_id else {}
    return render(request, 'core/sell_catalog.html', {'products':products[:100], 'q':q, 'stocks':stocks, 'active_branch':get_object_or_404(Branch,pk=branch_id) if branch_id and Branch.objects.filter(pk=branch_id).exists() else None})

@login_required
def my_schedule(request):
    start = timezone.localdate()
    shifts = Shift.objects.filter(employee=request.user, date__gte=start-timedelta(days=7), date__lte=start+timedelta(days=30)).select_related('branch').order_by('date','shift_type')
    return render(request, 'core/my_schedule.html', {'shifts':shifts})

@login_required
def branch_switch(request):
    if request.method == 'POST':
        branch_id = request.POST.get('branch_id')
        p = profile(request.user)
        allowed = Branch.objects.filter(is_active=True)
        if not (request.user.is_superuser or (p and p.role in ['owner','admin'])):
            allowed = allowed.filter(Q(employees__user=request.user)|Q(assigned_employees__user=request.user))
        branch = allowed.filter(pk=branch_id).first()
        if branch:
            request.session['active_branch_id'] = branch.pk
            messages.success(request, f'Активный филиал: {branch.name}.')
        else:
            messages.error(request, 'У вас нет доступа к выбранному филиалу.')
    return redirect(request.POST.get('next') or 'dashboard')

@login_required
def return_list(request):
    p=profile(request.user); qs=ReturnRecord.objects.select_related('sale','product','branch','seller','reviewed_by').order_by('-created_at')
    if not is_manager(request.user): qs=qs.filter(seller=request.user)
    elif p and p.role in ['manager','warehouse'] and p.branch_id: qs=qs.filter(branch=p.branch)
    return render(request,'core/returns.html',{'records':qs[:150], 'can_review':is_manager(request.user)})

@login_required
def return_create(request):
    form=ReturnRecordForm(request.POST or None)
    p=profile(request.user)
    if request.method=='POST' and form.is_valid():
        item=form.save(commit=False); item.seller=request.user
        item.branch=item.sale.branch
        if not is_manager(request.user) and item.sale.seller_id != request.user.id:
            messages.error(request,'Можно оформить возврат только по своему чеку.')
        else:
            sold_quantity=sum(x.quantity for x in item.sale.items.filter(product=item.product))
            already_requested=sum(ReturnRecord.objects.filter(sale=item.sale, product=item.product, status__in=['pending','approved']).values_list('quantity', flat=True))
            if sold_quantity == 0 or item.quantity + already_requested > sold_quantity:
                messages.error(request,'Количество превышает доступное количество товара в чеке с учётом уже оформленных заявок.')
            else:
                item.save(); messages.success(request,'Заявка на возврат/брак отправлена на проверку.'); return redirect('return_list')
    if not is_manager(request.user): form.fields['sale'].queryset=Sale.objects.filter(seller=request.user, is_returned=False)
    elif p and p.role in ['manager','warehouse'] and p.branch_id: form.fields['sale'].queryset=Sale.objects.filter(branch=p.branch, is_returned=False)
    return render(request,'core/form.html',{'form':form,'title':'Оформить возврат или брак'})

@login_required
def return_review(request, pk, status):
    if request.method!='POST' or not is_manager(request.user) or status not in ['approved','rejected']: return redirect('return_list')
    item=get_object_or_404(ReturnRecord,pk=pk)
    if item.status != 'pending': return redirect('return_list')
    p=profile(request.user)
    if p and p.role in ['manager','warehouse'] and p.branch_id and item.branch_id!=p.branch_id: return redirect('return_list')
    with transaction.atomic():
        item.status=status; item.reviewed_by=request.user; item.reviewed_at=timezone.now(); item.save()
        if status=='approved':
            if item.kind=='return':
                stock,_=Stock.objects.select_for_update().get_or_create(branch=item.branch,product=item.product,defaults={'quantity':0})
                stock.quantity += item.quantity; stock.save(update_fields=['quantity'])
            else:
                # Брак учитывается отдельной заявкой и не возвращается в доступный остаток.
                pass
    messages.success(request,'Решение по заявке сохранено.')
    return redirect('return_list')

@login_required

def chat_list(request):
    p = profile(request.user)

    rooms = ChatRoom.objects.filter(is_active=True).filter(
        Q(room_type='open') |
        Q(room_type='main') |
        Q(room_type='branch', members=request.user) |
        Q(room_type='branch', branch__employees__user=request.user) |
        Q(room_type='branch', branch__assigned_employees__user=request.user)
    )

    if request.user.is_superuser or (p and p.role in ['owner', 'admin']):
        rooms = ChatRoom.objects.filter(is_active=True)

    rooms = rooms.distinct().select_related('branch')

    room_id = request.GET.get('room')
    room = rooms.filter(pk=room_id).first() if room_id else rooms.first()

    if request.method == 'POST' and room:
        form = ChatMessageForm(request.POST)

        if form.is_valid():
            msg = form.save(commit=False)
            msg.room = room
            msg.author = request.user
            msg.save()

            return redirect(f'/chat/?room={room.pk}')
    else:
        form = ChatMessageForm()

    messages_list = []

    if room:
        messages_list = list(
            room.messages
            .select_related('author')
            .order_by('-pk')[:100]
        )
        messages_list.reverse()

    return render(
        request,
        'core/chat.html',
        {
            'rooms': rooms,
            'room': room,
            'form': form,
            'messages_list': messages_list,
        }
    )
