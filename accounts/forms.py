import json
from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, StudentProfile, Skill


class RegisterForm(UserCreationForm):
    role = forms.ChoiceField(
        choices=[
            (User.Role.STUDENT, 'Student'),
            (User.Role.RECRUITER, 'Recruiter'),
        ],
        widget=forms.RadioSelect,
    )
    email = forms.EmailField(required=True)
    full_name = forms.CharField(max_length=150, required=False, help_text="Required for students")
    roll_number = forms.CharField(max_length=32, required=False, help_text="Required for students")

    class Meta:
        model = User
        fields = ['username', 'email', 'phone', 'role']

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get('role')
        if role == User.Role.STUDENT:
            if not cleaned.get('full_name'):
                self.add_error('full_name', 'Full name is required for student registration.')
            roll = cleaned.get('roll_number')
            if not roll:
                self.add_error('roll_number', 'Roll number is required for student registration.')
            elif StudentProfile.objects.filter(roll_number=roll).exists():
                self.add_error('roll_number', 'This roll number is already registered.')
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = self.cleaned_data['role']
        user.phone = self.cleaned_data.get('phone', '')
        if commit:
            user.save()
            if user.role == User.Role.STUDENT:
                StudentProfile.objects.create(
                    user=user,
                    full_name=self.cleaned_data['full_name'],
                    roll_number=self.cleaned_data['roll_number'],
                )
        return user


class StudentProfileForm(forms.ModelForm):
    skills_text = forms.CharField(
        required=False,
        label="Skills (comma-separated)",
        help_text="e.g. python, django, react, sql, docker",
    )
    projects_text = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 4}),
        label="Projects (One per line: Title | Tech Stack | Description)",
        help_text="Format: Portfolio App | Django, Tailwind | Built a fullstack placement tracker",
    )

    class Meta:
        model = StudentProfile
        fields = [
            'full_name', 'roll_number', 'branch', 'graduation_year',
            'cgpa', 'backlogs', 'resume', 'linkedin_url', 'github_url', 'bio'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['skills_text'].initial = ', '.join(
                self.instance.skills.values_list('name', flat=True)
            )
            lines = []
            for p in (self.instance.projects or []):
                if isinstance(p, dict):
                    lines.append(f"{p.get('title', '')} | {p.get('tech', '')} | {p.get('description', '')}")
            self.fields['projects_text'].initial = '\n'.join(lines)

    def save(self, commit=True):
        profile = super().save(commit=False)
        raw_projects = self.cleaned_data.get('projects_text', '').strip()
        projects_list = []
        if raw_projects:
            for line in raw_projects.splitlines():
                parts = [p.strip() for p in line.split('|')]
                if parts and parts[0]:
                    projects_list.append({
                        'title': parts[0],
                        'tech': parts[1] if len(parts) > 1 else '',
                        'description': parts[2] if len(parts) > 2 else '',
                    })
        profile.projects = projects_list
        if commit:
            profile.save()
            raw_skills = self.cleaned_data.get('skills_text', '')
            skill_names = {s.strip().lower() for s in raw_skills.split(',') if s.strip()}
            skill_objs = []
            for name in skill_names:
                obj, _ = Skill.objects.get_or_create(name=name)
                skill_objs.append(obj)
            profile.skills.set(skill_objs)
        return profile
