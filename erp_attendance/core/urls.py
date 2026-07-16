from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('attendance/mark/', views.mark_attendance, name='mark_attendance'),
    path('attendance/list/', views.attendance_list, name='attendance_list'),
    path('attendance/report/daily/', views.daily_report, name='daily_report'),
    path('attendance/report/monthly/', views.monthly_report, name='monthly_report'),
    path('hr/dashboard/', views.hr_dashboard, name='hr_dashboard'),
    path('hr/analytics/', views.hr_analytics, name='hr_analytics'),
    path('hr/employee/add/', views.employee_add, name='employee_add'),
    path('hr/employee/edit/<int:pk>/', views.employee_edit, name='employee_edit'),
    path('hr/employee/delete/<int:pk>/', views.employee_delete, name='employee_delete'),
    path('hr/employees/search/', views.search_employees, name='search_employees'),
    path('attendance/export/csv/', views.export_csv, name='export_csv'),
    path('attendance/export/excel/', views.export_excel, name='export_excel'),
]
