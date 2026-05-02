"""
Public tenant endpoints - accessible without tenant context.

These URLs are accessed at /api/ without a schema_name in the path.
For example: /api/auth/tenant-signup/ and /api/auth/tenant-login/
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from .views import TenantViewSet, SignupView, LoginView, TenantSignupView, TenantLoginView


router = DefaultRouter()
router.register(r'tenants', TenantViewSet, basename='tenant')

urlpatterns = [
    path('', include(router.urls)),
    # Public tenant authentication endpoints
    path('auth/tenant-signup/', TenantSignupView.as_view(), name='tenant-signup'),
    path('auth/tenant-login/', TenantLoginView.as_view(), name='tenant-login'),
    # Legacy authentication endpoints
    path('auth/signup/', SignupView.as_view(), name='signup'),
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
]
