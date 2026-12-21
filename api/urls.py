from django.urls import path, include
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from .views import JobViewSet, MyApplicationViewSet, placement_stats_view

router = DefaultRouter()
router.register(r'jobs', JobViewSet, basename='api-jobs')
router.register(r'applications', MyApplicationViewSet, basename='api-applications')

urlpatterns = [
    path('auth/token/', obtain_auth_token, name='api_token_auth'),
    path('stats/', placement_stats_view, name='api_stats'),
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('', include(router.urls)),
]
