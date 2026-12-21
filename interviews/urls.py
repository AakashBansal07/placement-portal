from django.urls import path
from . import views

urlpatterns = [
    path('', views.interview_calendar_view, name='interview_calendar'),
    path('events/', views.interview_events_json, name='interview_events'),
    path('schedule/<int:app_id>/', views.schedule_interview_view, name='schedule_interview'),
    path('<int:pk>/ics/', views.download_interview_ics, name='download_interview_ics'),
]
