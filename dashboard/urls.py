from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('mayor/', views.mayor_dashboard, name='mayor'),
    path('department/', views.department_dashboard, name='department'),
    path('department/reports/', views.department_reports, name='department_reports'),
    path('ai-chat/', views.ai_chat, name='ai_chat'),
    path('ai-assistant/', views.ai_chat_page, name='ai_chat_page'),
    path('ai-assistant/api/', views.ai_chat_api, name='ai_chat_api'),
    path('ai-assistant/clear/', views.clear_ai_history, name='clear_ai_history'),
    path('analytics-data/', views.analytics_data, name='analytics_data'),
    path('heatmap-data/', views.heatmap_data, name='heatmap_data'),
    path('generate-report/', views.generate_report, name='generate_report'),
]
