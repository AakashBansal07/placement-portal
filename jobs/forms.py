from django import forms
from accounts.models import Skill, StudentProfile
from .models import Job


class JobForm(forms.ModelForm):
    skills_text = forms.CharField(
        required=False,
        label="Required Skills (comma-separated)",
        help_text="e.g. python, django, postgresql, rest api",
    )
    allowed_branches = forms.MultipleChoiceField(
        choices=StudentProfile.BRANCH_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
        help_text="Leave empty to allow all branches.",
    )

    class Meta:
        model = Job
        fields = [
            'title', 'job_type', 'description', 'location', 'is_remote',
            'salary_min', 'salary_max', 'min_cgpa', 'max_backlogs',
            'allowed_branches', 'graduation_year', 'deadline', 'openings', 'status'
        ]
        widgets = {
            'deadline': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['skills_text'].initial = ', '.join(
                self.instance.required_skills.values_list('name', flat=True)
            )
            self.fields['allowed_branches'].initial = self.instance.allowed_branches or []

    def save(self, commit=True):
        job = super().save(commit=False)
        job.allowed_branches = list(self.cleaned_data.get('allowed_branches') or [])
        if commit:
            job.save()
            raw = self.cleaned_data.get('skills_text', '')
            names = {s.strip().lower() for s in raw.split(',') if s.strip()}
            objs = [Skill.objects.get_or_create(name=n)[0] for n in names]
            job.required_skills.set(objs)
        return job
