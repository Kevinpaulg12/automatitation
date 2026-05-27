from django.urls import path, include
from django.contrib.auth.views import LogoutView
from . import views
from .api import urls as api_urls

app_name = 'movilizacion'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('registro/', views.RegistroView.as_view(), name='registro'),
    
    path('solicitud/nueva/', views.SolicitudCreateView.as_view(), name='crear_solicitud'),
    
    path('dashboard/', views.AdminDashboardView.as_view(), name='dashboard'),
    path('panel-unificado/', views.PanelUnificadoAdminView.as_view(), name='panel_unificado'),
    path('conductores/', views.ConductoresAdminView.as_view(), name='conductores_admin'),
    
    path('solicitud/<int:pk>/gestionar/', views.SolicitudGestionView.as_view(), name='gestion_solicitud'),
    
    path('solicitud/<int:solicitud_id>/orden/', views.generar_orden_docx, name='generar_orden'),
    
    path('reporte/excel/', views.ReporteExcelView.as_view(), name='reporte_excel'),
    
    path('chofer/viajes/', views.ChoferViajesView.as_view(), name='chofer_viajes'),
    path('chofer/km/<int:solicitud_id>/registrar/', views.RegistrarKmFinalView.as_view(), name='registrar_km'),
    
    path('mantenimiento/', views.MantenimientoPanelView.as_view(), name='mantenimiento_panel'),
    path('mantenimiento/<int:vehiculo_id>/mantenimiento/', views.RegistrarMantenimientoView.as_view(), name='registrar_mantenimiento'),
    path('mantenimiento/<int:vehiculo_id>/problema/', views.ReportarProblemaView.as_view(), name='reportar_problema'),
    path('mantenimiento/<int:vehiculo_id>/nota/', views.AgregarNotaView.as_view(), name='agregar_nota'),
    
    path('api/', include(api_urls)),
]
