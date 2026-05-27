from django.views.generic import TemplateView, ListView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect
from django.contrib import messages
from django.db.models import F

from ..models import Vehiculo
from ..services import FlotaService


class MantenimientoAccessMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.rol in ['MANTENIMIENTO', 'ADMIN']
    
    def handle_no_permission(self):
        messages.error(self.request, "No tienes acceso a esta sección.")
        return redirect('movilizacion:home')


class MantenimientoPanelView(LoginRequiredMixin, MantenimientoAccessMixin, ListView):
    template_name = 'movilizacion/mantenimiento_panel.html'
    context_object_name = 'vehiculos'
    paginate_by = 20
    
    def get_queryset(self):
        return FlotaService.get_vehiculos_para_mantenimiento()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        for vehiculo in context['vehiculos']:
            vehiculo.estado_info = FlotaService.get_estado_vehiculo(vehiculo)
        
        context['stats'] = FlotaService.get_vehiculos_por_estado()
        
        return context


class RegistrarMantenimientoView(LoginRequiredMixin, MantenimientoAccessMixin, TemplateView):
    template_name = 'movilizacion/registrar_mantenimiento.html'
    
    def post(self, request, *args, **kwargs):
        vehiculo_id = kwargs.get('vehiculo_id')
        km_actual = request.POST.get('km_actual')
        notas = request.POST.get('notas', '')
        
        if not km_actual:
            messages.error(request, "Debe ingresar el kilometraje actual.")
            return redirect('movilizacion:mantenimiento_panel')
        
        try:
            km_actual = int(km_actual)
        except ValueError:
            messages.error(request, "El kilometraje debe ser un número válido.")
            return redirect('movilizacion:mantenimiento_panel')
        
        vehiculo, mensaje = FlotaService.registrar_mantenimiento(
            vehiculo_id, 
            km_actual, 
            notas
        )
        
        if vehiculo:
            messages.success(request, mensaje)
        else:
            messages.error(request, mensaje)
        
        return redirect('movilizacion:mantenimiento_panel')


class ReportarProblemaView(LoginRequiredMixin, MantenimientoAccessMixin, TemplateView):
    template_name = 'movilizacion/reportar_problema.html'
    
    def post(self, request, *args, **kwargs):
        vehiculo_id = kwargs.get('vehiculo_id')
        estado = request.POST.get('estado')
        notas = request.POST.get('notas', '')
        
        if not estado:
            messages.error(request, "Debe seleccionar un estado.")
            return redirect('movilizacion:mantenimiento_panel')
        
        vehiculo, mensaje = FlotaService.reportar_problema(vehiculo_id, estado, notas)
        
        if vehiculo:
            messages.warning(request, mensaje)
        else:
            messages.error(request, mensaje)
        
        return redirect('movilizacion:mantenimiento_panel')


class AgregarNotaView(LoginRequiredMixin, MantenimientoAccessMixin, TemplateView):
    
    def post(self, request, *args, **kwargs):
        vehiculo_id = kwargs.get('vehiculo_id')
        nota = request.POST.get('nota', '')
        
        if not nota:
            messages.error(request, "Debe ingresar una nota.")
            return redirect('movilizacion:mantenimiento_panel')
        
        vehiculo, mensaje = FlotaService.agregar_nota(vehiculo_id, nota)
        
        if vehiculo:
            messages.success(request, mensaje)
        else:
            messages.error(request, mensaje)
        
        return redirect('movilizacion:mantenimiento_panel')
