from django.views.generic import ListView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.contrib import messages

from ..models import Solicitud
from ..forms import SolicitudForm


class HomeView(LoginRequiredMixin, ListView):
    model = Solicitud
    template_name = 'movilizacion/index.html'
    context_object_name = 'mis_solicitudes'

    def get_queryset(self):
        return Solicitud.objects.filter(usuario_solicitante=self.request.user).order_by('-fecha_solicitud')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            if request.user.rol == 'ADMIN':
                return redirect('movilizacion:dashboard')
            elif request.user.rol == 'CHOFER':
                return redirect('movilizacion:chofer_viajes')
            elif request.user.rol == 'MANTENIMIENTO':
                return redirect('movilizacion:mantenimiento_panel')
        return super().dispatch(request, *args, **kwargs)


class SolicitudCreateView(LoginRequiredMixin, CreateView):
    model = Solicitud
    template_name = 'movilizacion/solicitud.html'
    form_class = SolicitudForm
    success_url = reverse_lazy('movilizacion:home')

    def form_valid(self, form):
        form.instance.usuario_solicitante = self.request.user
        form.instance.estado = 'PENDIENTE'
        messages.success(self.request, "✅ Tu solicitud ha sido enviada y está a la espera de revisión por la administración.")
        return super().form_valid(form)
