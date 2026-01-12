from django.contrib import admin
from .models import AIConversation, AccomplishmentReport


@admin.register(AIConversation)
class AIConversationAdmin(admin.ModelAdmin):
    list_display = ['user', 'question', 'created_at']
    list_filter = ['created_at']
    search_fields = ['question', 'answer']


@admin.register(AccomplishmentReport)
class AccomplishmentReportAdmin(admin.ModelAdmin):
    list_display = ['title', 'period_start', 'period_end', 'generated_by', 'created_at']
    list_filter = ['created_at']
    search_fields = ['title', 'content']
