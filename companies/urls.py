from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.company_register_view, name='company_register'),
    path('pending/', views.pending_companies_view, name='pending_companies'),
    path('<int:pk>/approval/', views.toggle_company_approval_view, name='toggle_company_approval'),
]
