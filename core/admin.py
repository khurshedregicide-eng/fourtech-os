from django.contrib import admin
from .models import Branch, EmployeeProfile, Product, Stock, Sale, SaleItem, Attendance, Shift, Expense, PayrollPayment, ShiftClosing




class SaleItemInline(admin.TabularInline): 
	model=SaleItem; 
	extra=1

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin): 
	list_display=('id','branch','seller','created_at','payment_method','is_returned'); 
	list_filter=('branch','payment_method','is_returned','created_at'); inlines=[SaleItemInline]

@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin): 
	list_display=('user','role','branch','schedule_type','sales_percent','is_active'); 
	list_filter=('role','branch','schedule_type','is_active')

@admin.register(Stock)
class StockAdmin(admin.ModelAdmin): 
	list_display=('branch','product','quantity'); 
	list_filter=('branch',)

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin): 
	list_display=('employee','branch','shift_start','outfit_status'); 
	list_filter=('branch','outfit_status')

	
admin.site.register([Branch,Product,SaleItem,Shift,Expense,PayrollPayment])
admin.site.site_header='FOURTECH OS — управление сетью'
admin.site.site_title='FOURTECH OS'
admin.site.index_title='Администрирование'


@admin.register(ShiftClosing)
class ShiftClosingAdmin(admin.ModelAdmin):
    list_display = ('id', 'attendance', 'submitted_at', 'status', 'reviewed_by')
    list_filter = ('status', 'submitted_at', 'attendance__branch')
    search_fields = ('attendance__employee__username', 'attendance__employee__first_name', 'attendance__employee__last_name')
    readonly_fields = ('submitted_at', 'reviewed_at')

from .models import ReturnRecord, BonusTier, ChatRoom, ChatMessage
admin.site.register([ReturnRecord, BonusTier, ChatRoom, ChatMessage])
