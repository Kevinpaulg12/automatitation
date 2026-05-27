from .auth_views import CustomLoginView, RegistroView
from .solicitud_views import HomeView, SolicitudCreateView
from .chofer_views import ChoferViajesView, RegistrarKmFinalView
from .mantenimiento_views import MantenimientoPanelView, RegistrarMantenimientoView, ReportarProblemaView, AgregarNotaView
from .admin_views import AdminDashboardView, SolicitudGestionView, generar_orden_docx, ReporteExcelView, PanelUnificadoAdminView, ConductoresAdminView

__all__ = [
    'CustomLoginView',
    'RegistroView',
    'HomeView',
    'SolicitudCreateView',
    'ChoferViajesView',
    'RegistrarKmFinalView',
    'MantenimientoPanelView',
    'RegistrarMantenimientoView',
    'ReportarProblemaView',
    'AgregarNotaView',
    'AdminDashboardView',
    'SolicitudGestionView',
    'generar_orden_docx',
    'ReporteExcelView',
    'PanelUnificadoAdminView',
    'ConductoresAdminView',
]
