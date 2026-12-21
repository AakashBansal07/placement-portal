from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, StudentProfile, Skill


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'role', 'is_active', 'date_joined']
    list_filter = ['role', 'is_active']
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Portal Info', {'fields': ('role', 'phone', 'avatar')}),
    )


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'roll_number', 'branch', 'graduation_year', 'cgpa', 'backlogs', 'is_placed']
    list_filter = ['branch', 'graduation_year', 'is_placed']
    search_fields = ['full_name', 'roll_number', 'user__email']
    filter_horizontal = ['skills']


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    search_fields = ['name']
