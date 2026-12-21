from django.contrib import admin
from .models import Application, ApplicationStatusLog


class StatusLogInline(admin.TabularInline):
    model = ApplicationStatusLog
    extra = 0
    readonly_fields = ['old_status', 'new_status', 'changed_by', 'changed_at']


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ['student', 'job', 'status', 'match_score', 'applied_at']
    list_filter = ['status', 'job__company']
    search_fields = ['student__full_name', 'student__roll_number', 'job__title']
    inlines = [StatusLogInline]
