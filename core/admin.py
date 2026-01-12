from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Department, Barangay, ActivityLog


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'role', 'department', 'barangay', 'is_active']
    list_filter = ['role', 'is_active', 'department', 'barangay']
    fieldsets = BaseUserAdmin.fieldsets + (
        ('iMayor Info', {'fields': ('role', 'phone', 'department', 'barangay', 'avatar')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('iMayor Info', {'fields': ('role', 'phone', 'department', 'barangay')}),
    )


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'head_name', 'contact_email']
    search_fields = ['name', 'code']


@admin.register(Barangay)
class BarangayAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'captain_name', 'population']
    search_fields = ['name', 'code']


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'action', 'created_at', 'ip_address']
    list_filter = ['action', 'created_at']
    search_fields = ['user__username', 'description']
