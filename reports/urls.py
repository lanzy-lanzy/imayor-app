from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.citizen_dashboard, name='citizen_dashboard'),
    path('submit/', views.submit_report, name='submit'),
    path('my-reports/', views.my_reports, name='my_reports'),
    path('map/', views.reports_map, name='map'),
    path('<int:pk>/', views.report_detail, name='detail'),
    path('<int:pk>/update-status/', views.update_report_status, name='update_status'),
    path('<int:pk>/add-comment/', views.add_comment, name='add_comment'),
    path('<int:pk>/history/', views.report_history, name='history'),
    path('api/geojson/', views.api_reports_geojson, name='api_geojson'),
]
