from django.contrib import admin

# Register your models here.
from .models import Usuario, Vehiculo, Chofer, Solicitud

@admin.register(Vehiculo)
class VehiculoAdmin(admin.ModelAdmin):
    # Aquí verás el semáforo de mantenimiento en la lista
    list_display = ('placa', 'modelo', 'km_actual', 'alerta_mantenimiento')

@admin.register(Chofer)
class ChoferAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'cedula', 'licencia')

admin.site.register(Usuario)
admin.site.register(Solicitud)