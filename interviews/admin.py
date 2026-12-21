from django.contrib import admin
from .models import Interview


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = ['application', 'scheduled_at', 'duration_minutes', 'mode', 'link_or_venue']
    list_filter = ['mode']
