from django.urls import path, include
from rest_framework.routers import DefaultRouter
from integrations.views import WhatsAppAccountViewSet

router = DefaultRouter()
router.register(r'whatsapp-accounts', WhatsAppAccountViewSet, basename='whatsapp-account')

urlpatterns = [
    path('', include(router.urls)),
]
