from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('mayor/', views.mayor_dashboard, name='mayor'),
    path('department/', views.department_dashboard, name='department'),
    path('department/reports/', views.department_reports, name='department_reports'),
    path('ai-chat/', views.ai_chat, name='ai_chat'),
    path('analytics-data/', views.analytics_data, name='analytics_data'),
    path('heatmap-data/', views.heatmap_data, name='heatmap_data'),
    path('generate-report/', views.generate_report, name='generate_report'),
]
