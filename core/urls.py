from django.urls import path
from . import views



urlpatterns=[
 path('',views.dashboard,name='dashboard'),
 path('sales/',views.sales_list,name='sales'),
 path('sales/new/',views.sale_create,name='sale_create'),
 
 path('employees/',views.employees,name='employees'),
 path('employees/<int:user_id>/report/',views.employee_report,name='employee_report'),
 path('my-report/',views.employee_report,name='my_report'),


 path('attendance/new/',views.attendance_create,name='attendance_create'),
 path('attendance/',views.attendance_list,name='attendance_list'),
 path('attendance/<int:pk>/<str:status>/',views.attendance_review,name='attendance_review'),
 path('shift-closing/new/', views.shift_closing_create, name='shift_closing_create'),
 path('shift-closings/', views.shift_closing_list, name='shift_closing_list'),
 path('shift-closings/<int:pk>/<str:status>/', views.shift_closing_review, name='shift_closing_review'),
 path('stock/',views.stock_list,name='stock'),path('schedule/',views.schedule,name='schedule'),
 path('schedule/new/',views.shift_create,name='shift_create'),
 path('expenses/new/',views.expense_create,name='expense_create'),
]
urlpatterns += [
 path('sell/', views.sell_catalog, name='sell_catalog'),
 path('my-schedule/', views.my_schedule, name='my_schedule'),
 path('branch/switch/', views.branch_switch, name='branch_switch'),
 path('returns/', views.return_list, name='return_list'),
 path('returns/new/', views.return_create, name='return_create'),
 path('returns/<int:pk>/<str:status>/', views.return_review, name='return_review'),
 path('chat/', views.chat_list, name='chat'),
]
