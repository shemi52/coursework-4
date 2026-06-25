from django import forms
from .models import Vacancy, Application, Company


class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ['name', 'description', 'logo', 'logo_url', 'website', 'city']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }


class VacancyForm(forms.ModelForm):
    class Meta:
        model = Vacancy
        fields = [
            'title', 'description', 'category',
            'salary_from', 'salary_to',
            'employment_type', 'location', 'experience',
            'skills_required', 'requirements', 'is_active',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 6}),
            'requirements': forms.Textarea(attrs={'rows': 4}),
            'skills_required': forms.Textarea(attrs={'rows': 3}),
        }


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['cover_letter', 'resume']
        widgets = {
            'cover_letter': forms.Textarea(attrs={'rows': 6}),
        }
