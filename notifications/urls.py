from django.urls import path
from . import views

urlpatterns = [
    path('', views.notification_list_view, name='notification_list'),
    path('mark-read/', views.mark_all_read_view, name='notifications_mark_read'),
]
