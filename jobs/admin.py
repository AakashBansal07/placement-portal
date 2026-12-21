from django.contrib import admin
from .models import Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'company', 'job_type', 'min_cgpa', 'deadline', 'openings', 'status']
    list_filter = ['job_type', 'status', 'is_remote', 'graduation_year']
    search_fields = ['title', 'company__name', 'location']
    filter_horizontal = ['required_skills']
