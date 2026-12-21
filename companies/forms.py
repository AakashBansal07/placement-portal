from django import forms
from .models import Company


class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ['name', 'logo', 'website', 'industry', 'location', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }
