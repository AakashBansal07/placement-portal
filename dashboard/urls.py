from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_redirect_view, name='dashboard_redirect'),
    path('student/', views.student_dashboard_view, name='student_dashboard'),
    path('recruiter/', views.recruiter_dashboard_view, name='recruiter_dashboard'),
    path('admin/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin/users/<int:user_id>/toggle/', views.toggle_user_active_view, name='toggle_user_active'),
    path('admin/export/', views.export_placement_report_csv, name='export_placement_report'),
    path('api/<slug:chart_name>/', views.chart_data_api, name='chart_data_api'),
]
