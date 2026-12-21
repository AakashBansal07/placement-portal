from django.urls import path
from . import views

urlpatterns = [
    path('', views.my_applications_view, name='my_applications'),
    path('<int:job_id>/apply/', views.apply_job_view, name='apply_job'),
    path('<int:pk>/status/', views.update_application_status_view, name='update_application_status'),
    path('<int:pk>/withdraw/', views.withdraw_application_view, name='withdraw_application'),
]
