from django.urls import path
from . import views
from applications import views as app_views

urlpatterns = [
    path('', views.job_list_view, name='job_list'),
    path('create/', views.job_create_view, name='job_create'),
    path('<int:pk>/', views.job_detail_view, name='job_detail'),
    path('<int:pk>/edit/', views.job_edit_view, name='job_edit'),
    path('<int:pk>/close/', views.job_toggle_status_view, name='job_toggle_status'),
    path('<int:pk>/applicants/', app_views.job_applicants_view, name='job_applicants'),
    path('<int:pk>/applicants/export/', app_views.export_applicants_csv, name='export_applicants_csv'),
]
