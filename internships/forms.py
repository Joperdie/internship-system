from django import forms

from .models import InternshipRequest, StudentProfile


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ('student_id', 'major', 'gpa')

    def clean_gpa(self):
        gpa = self.cleaned_data['gpa']
        if gpa < 2:
            raise forms.ValidationError("GPA must be at least 2.00 to apply for an internship.")
        return gpa


class InternshipRequestForm(forms.ModelForm):
    class Meta:
        model = InternshipRequest
        fields = ('company_name', 'position', 'start_date', 'end_date')
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean(self):
        data = super().clean()
        start, end = data.get('start_date'), data.get('end_date')
        if start and end and start >= end:
            raise forms.ValidationError("Start date must be before end date.")
        return data
