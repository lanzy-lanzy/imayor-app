from django.contrib import admin
from .models import IssueType, Report, ReportComment


class ReportCommentInline(admin.TabularInline):
    model = ReportComment
    extra = 0


@admin.register(IssueType)
class IssueTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'department', 'priority_weight']
    list_filter = ['department']
    search_fields = ['name', 'code']


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'issue_type', 'status', 'priority', 'reporter', 'barangay', 'created_at']
    list_filter = ['status', 'priority', 'issue_type', 'barangay', 'assigned_department']
    search_fields = ['title', 'description', 'reporter__username']
    date_hierarchy = 'created_at'
    inlines = [ReportCommentInline]
    
    fieldsets = (
        ('Report Info', {'fields': ('reporter', 'issue_type', 'title', 'description', 'photo')}),
        ('Location', {'fields': ('barangay', 'latitude', 'longitude', 'address_details')}),
        ('Status', {'fields': ('status', 'priority')}),
        ('Assignment', {'fields': ('assigned_department', 'assigned_to')}),
        ('Resolution', {'fields': ('resolution_notes', 'resolved_at')}),
    )


@admin.register(ReportComment)
class ReportCommentAdmin(admin.ModelAdmin):
    list_display = ['report', 'author', 'is_internal', 'created_at']
    list_filter = ['is_internal', 'created_at']
