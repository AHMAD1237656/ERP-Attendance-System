from django import forms
from .models import Attendance
from django import forms
from .models import Employee

class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ['user', 'department', 'designation']

class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ['status']
