from django.contrib.auth.views import LoginView
from django.views.generic import CreateView
from django.urls import reverse_lazy

from ..models import Usuario
from ..forms import RegistroUsuarioForm, CustomAuthenticationForm


class CustomLoginView(LoginView):
    template_name = 'log-in.html'
    authentication_form = CustomAuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):
        user = self.request.user
        if user.rol == 'ADMIN':
            return reverse_lazy('movilizacion:dashboard')
        elif user.rol == 'CHOFER':
            return reverse_lazy('movilizacion:chofer_viajes')
        elif user.rol == 'MANTENIMIENTO':
            return reverse_lazy('movilizacion:mantenimiento_panel')
        return reverse_lazy('movilizacion:home')


class RegistroView(CreateView):
    model = Usuario
    form_class = RegistroUsuarioForm
    template_name = 'sig-in.html'
    success_url = reverse_lazy('movilizacion:login')
