from django.contrib import admin
from .models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['name', 'industry', 'location', 'owner', 'is_approved', 'created_at']
    list_filter = ['is_approved', 'industry']
    search_fields = ['name', 'owner__username']
    actions = ['approve_selected']

    @admin.action(description='Approve selected companies')
    def approve_selected(self, request, queryset):
        for comp in queryset:
            comp.is_approved = True
            comp.save()
