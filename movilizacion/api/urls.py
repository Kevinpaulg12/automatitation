from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SolicitudViewSet, VehiculoViewSet

router = DefaultRouter()
router.register(r'solicitudes', SolicitudViewSet, basename='solicitud')
router.register(r'vehiculos', VehiculoViewSet, basename='vehiculo')

urlpatterns = [
    path('', include(router.urls)),
]
