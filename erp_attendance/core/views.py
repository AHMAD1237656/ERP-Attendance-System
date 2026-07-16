from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Attendance, Employee
from .forms import AttendanceForm, EmployeeForm
from django.utils import timezone
from django.db.models import Count, Q
import datetime
import csv
from django.http import HttpResponse
import xlwt
from django.core.mail import send_mail

@login_required
def mark_attendance(request):
    try:
        employee = Employee.objects.get(user=request.user)
    except Employee.DoesNotExist:
        messages.error(request, 'You do not have an employee profile to mark attendance.')
        return redirect('dashboard')

    today = timezone.now().date()
    existing_record = Attendance.objects.filter(employee=employee, date=today).first()
    if existing_record:
        messages.warning(request, 'Your attendance for today has already been recorded.')
        return redirect('attendance_list')

    if request.method == 'POST':
        form = AttendanceForm(request.POST)
        if form.is_valid():
            attendance = form.save(commit=False)
            attendance.employee = employee
            attendance.save()

            # Email notification logic
            if attendance.status in ['Absent', 'Late']:
                send_mail(
                    subject=f"Attendance Alert - {attendance.status}",
                    message=f"Dear {employee.user.get_full_name()},\n\nYour attendance for {attendance.date} is marked as {attendance.status}. Please contact HR if this is incorrect.",
                    from_email='75ahmadjutt@gmail.com',
                    recipient_list=[employee.user.email],
                    fail_silently=False,
                )

                # Notify HR/Admin
                send_mail(
                    subject=f"Employee {attendance.status} Alert",
                    message=f"{employee.user.get_full_name()} is marked as {attendance.status} on {attendance.date}.",
                    from_email='your_email@gmail.com',
                    recipient_list=['hr_team@company.com'],
                    fail_silently=False,
                )

            return redirect('attendance_list')
    else:
        form = AttendanceForm()
    return render(request, 'mark_attendance.html', {'form': form})


@login_required
def export_excel(request):
    response = HttpResponse(content_type='application/ms-excel')
    response['Content-Disposition'] = 'attachment; filename="attendance.xls"'

    wb = xlwt.Workbook(encoding='utf-8')
    ws = wb.add_sheet('Attendance')

    # Header row
    row_num = 0
    columns = ['Employee', 'Date', 'Status']
    for col_num, col_name in enumerate(columns):
        ws.write(row_num, col_num, col_name)

    # Data rows
    records = Attendance.objects.all()
    for record in records:
        row_num += 1
        ws.write(row_num, 0, record.employee.user.get_full_name())
        ws.write(row_num, 1, str(record.date))
        ws.write(row_num, 2, record.status)

    wb.save(response)
    return response


@login_required
def export_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="attendance.csv"'

    writer = csv.writer(response)
    writer.writerow(['Employee', 'Date', 'Status'])   # Header row

    records = Attendance.objects.all()
    for record in records:
        writer.writerow([record.employee.user.get_full_name(), record.date, record.status])

    return response


@login_required
def search_employees(request):
    query = request.GET.get('q')          # Keyword input (name/designation)
    department = request.GET.get('department') # Department filter
    employees = Employee.objects.all()

    if query:
        employees = employees.filter(
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(designation__icontains=query)
        )
    if department:
        employees = employees.filter(department__name__icontains=department)

    return render(request, 'search_employees.html', {
        'employees': employees,
        'query': query,
        'department': department
    })

@login_required
def hr_dashboard(request):
    employees = Employee.objects.all()
    attendance_records = Attendance.objects.all()
    today = timezone.now().date()
    today_records = attendance_records.filter(date=today)

    stats = {
        'employees': employees.count(),
        'total_attendance': attendance_records.count(),
        'present_today': today_records.filter(status='Present').count(),
        'absent_today': today_records.filter(status='Absent').count(),
        'late_today': today_records.filter(status='Late').count(),
    }
    status_summary = attendance_records.values('status').annotate(count=Count('status'))

    return render(request, 'hr_dashboard.html', {
        'employees': employees,
        'attendance_records': attendance_records,
        'stats': stats,
        'today': today,
        'status_summary': status_summary,
    })

@login_required
def hr_analytics(request):
    month = request.GET.get('month')
    if month:
        year, month_num = map(int, month.split('-'))
        records = Attendance.objects.filter(date__year=year, date__month=month_num)
    else:
        current = timezone.now()
        records = Attendance.objects.filter(date__year=current.year, date__month=current.month)

    status_summary = records.values('status').annotate(count=Count('id'))
    department_summary = records.values('employee__department__name').annotate(count=Count('id'))
    chart_month = month or timezone.now().strftime('%Y-%m')

    return render(request, 'analytics.html', {
        'status_summary': status_summary,
        'department_summary': department_summary,
        'month': chart_month,
    })

@login_required
def employee_add(request):
    if request.method == 'POST':
        form = EmployeeForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('hr_dashboard')
    else:
        form = EmployeeForm()
    return render(request, 'employee_form.html', {'form': form})

@login_required
def employee_edit(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    if request.method == 'POST':
        form = EmployeeForm(request.POST, instance=employee)
        if form.is_valid():
            form.save()
            return redirect('hr_dashboard')
    else:
        form = EmployeeForm(instance=employee)
    return render(request, 'employee_form.html', {'form': form})

@login_required
def employee_delete(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    employee.delete()
    return redirect('hr_dashboard')

@login_required
def daily_report(request):
    date_str = request.GET.get('date')   # User se date input
    if date_str:
        date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
    else:
        date = timezone.now().date()     # Default: today

    records = Attendance.objects.filter(date=date)
    return render(request, 'daily_report.html', {'records': records, 'date': date})

@login_required
def monthly_report(request):
    month = request.GET.get('month')   # User se month input (YYYY-MM)
    if month:
        year, month_num = map(int, month.split('-'))
        records = Attendance.objects.filter(date__year=year, date__month=month_num)
    else:
        today = timezone.now()
        records = Attendance.objects.filter(date__year=today.year, date__month=today.month)

    summary = records.values('status').annotate(count=Count('status'))  # Group by status
    return render(request, 'monthly_report.html', {'records': records, 'summary': summary, 'month': month})

@login_required
def attendance_list(request):
    status_filter = request.GET.get('status')
    date_filter = request.GET.get('date')

    if request.user.is_superuser or request.user.groups.filter(name='HR').exists():
        records = Attendance.objects.all()
    else:
        employee = Employee.objects.get(user=request.user)
        records = Attendance.objects.filter(employee=employee)

    if status_filter:
        records = records.filter(status=status_filter)
    if date_filter:
        records = records.filter(date=date_filter)

    status_choices = [choice[0] for choice in Attendance._meta.get_field('status').choices]
    return render(request, 'attendance_list.html', {
        'records': records,
        'status_choices': status_choices,
        'selected_status': status_filter,
        'selected_date': date_filter,
    })

def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'home.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST['username']   # Form se username lena
        password = request.POST['password']   # Form se password lena
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        return render(request, 'login.html', {'error': 'Invalid credentials'})
    return render(request, 'login.html')

def logout_view(request):
    logout(request)   # Session destroy karna
    return redirect('login')

@login_required
def dashboard(request):
    if request.user.is_superuser:   # Agar Admin hai
        today = timezone.now().date()
        total_employees = Employee.objects.count()
        total_attendance = Attendance.objects.count()
        today_records = Attendance.objects.filter(date=today)
        stats = {
            'employees': total_employees,
            'total_attendance': total_attendance,
            'present_today': today_records.filter(status='Present').count(),
            'absent_today': today_records.filter(status='Absent').count(),
            'late_today': today_records.filter(status='Late').count(),
        }
        status_summary = Attendance.objects.values('status').annotate(count=Count('status'))
        return render(request, 'admin_dashboard.html', {
            'stats': stats,
            'today': today,
            'status_summary': status_summary,
        })
    elif request.user.groups.filter(name='HR').exists():   # Agar HR group me hai
        return redirect('hr_dashboard')
    else:   # Default Employee
        try:
            employee = Employee.objects.get(user=request.user)
            records = Attendance.objects.filter(employee=employee)
            stats = {
                'present': records.filter(status='Present').count(),
                'absent': records.filter(status='Absent').count(),
                'late': records.filter(status='Late').count(),
                'today_status': records.filter(date=timezone.now().date()).first(),
            }
        except Employee.DoesNotExist:
            stats = {
                'present': 0,
                'absent': 0,
                'late': 0,
                'today_status': None,
            }
        return render(request, 'employee_dashboard.html', {'stats': stats})
