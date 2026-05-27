from django.views.generic import TemplateView, CreateView, ListView, UpdateView
from django.contrib.auth.views import LoginView
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.decorators.http import require_http_methods

from ..models import Solicitud, Vehiculo, Chofer
from ..services import SolicitudService


class ChoferAccessMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.rol in ['CHOFER', 'ADMIN']
    
    def handle_no_permission(self):
        messages.error(self.request, "No tienes acceso a esta sección.")
        return redirect('movilizacion:home')


class ChoferViajesView(LoginRequiredMixin, ChoferAccessMixin, TemplateView):
    template_name = 'movilizacion/chofer_viajes.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        try:
            chofer = user.chofer_profile
        except AttributeError:
            chofer = None
            
        if not chofer:
            chofer = Chofer.objects.filter(cedula=user.username).first()
            
        if not chofer:
            context['error'] = "No tienes un registro de chofer asociado. Contacte al administrador del sistema."
            context['viajes_pendientes'] = []
            context['viajes_en_curso'] = []
            context['viajes_recientes'] = []
            return context
        
        context['chofer'] = chofer
        
        viajes = Solicitud.objects.filter(
            vehiculo__chofer_custodio=chofer,
            estado__in=['APROBADO', 'EN_CURSO']
        ).select_related('vehiculo', 'usuario_solicitante').order_by('fecha_salida')
        
        context['viajes_pendientes'] = viajes.filter(estado='APROBADO')
        context['viajes_en_curso'] = viajes.filter(estado='EN_CURSO')
        context['viajes_recientes'] = Solicitud.objects.filter(
            vehiculo__chofer_custodio=chofer,
            estado='FINALIZADO',
            fecha_km_ingresado__isnull=False
        ).order_by('-fecha_km_ingresado')[:5]
        
        return context


class RegistrarKmFinalView(LoginRequiredMixin, ChoferAccessMixin, TemplateView):
    template_name = 'movilizacion/registrar_km.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        solicitud_id = self.kwargs.get('solicitud_id')
        solicitud = get_object_or_404(Solicitud, id=solicitud_id)
        
        context['solicitud'] = solicitud
        context['km_inicial'] = solicitud.km_inicial
        
        return context
    
    def post(self, request, *args, **kwargs):
        solicitud_id = self.kwargs.get('solicitud_id')
        km_final = request.POST.get('km_final')
        
        if not km_final:
            messages.error(request, "Debe ingresar el kilometraje final.")
            return redirect('movilizacion:registrar_km', solicitud_id=solicitud_id)
        
        try:
            km_final = int(km_final)
        except ValueError:
            messages.error(request, "El kilometraje debe ser un número válido.")
            return redirect('movilizacion:registrar_km', solicitud_id=solicitud_id)
        
        solicitud_obj, mensaje = SolicitudService.registrar_km_final(
            solicitud_id, 
            km_final, 
            request.user
        )
        
        if solicitud_obj:
            messages.success(request, mensaje)
            return redirect('movilizacion:chofer_viajes')
        else:
            messages.error(request, mensaje)
            return redirect('movilizacion:registrar_km', solicitud_id=solicitud_id)
