import os
import django
from datetime import datetime, timedelta
from django.utils import timezone

# Configurar entorno de Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from movilizacion.models import Usuario, Chofer, Vehiculo, Solicitud

def main():
    print("[Script] Buscando entidades necesarias...")
    try:
        # Obtener los usuarios de prueba existentes
        solicitante = Usuario.objects.get(username='solicitante1')
        conductor = Usuario.objects.get(username='conductor1')
        chofer = conductor.chofer_profile
        vehiculo = Vehiculo.objects.get(placa='PEI-1234')
    except Exception as e:
        print(f"❌ Error al obtener entidades de la base de datos: {e}")
        print("Asegúrate de haber ejecutado el seed_data.py previamente.")
        return

    print("[Script] Creando solicitud en estado EN_CURSO...")
    ahora = timezone.now()
    
    # Crear la solicitud en curso (salida hace 1 hora, retorno en 4 horas)
    solicitud = Solicitud.objects.create(
        usuario_solicitante=solicitante,
        vehiculo=vehiculo,
        chofer=chofer,
        tipo_vehiculo='LIVIANO',
        destino='Guayaquil - Universidad de las Artes (Visita de Campo)',
        motivo='Inspección técnica de los convenios de vinculación y artísticos interinstitucionales.',
        num_pasajeros=2,
        fecha_salida=ahora - timedelta(hours=1),
        fecha_retorno_estimada=ahora + timedelta(hours=4),
        estado='EN_CURSO',
        codigo_contraloria='CGE-MOV-2026-999',
        km_salida=12500
    )
    print(f"✅ ¡Solicitud en curso generada exitosamente!")
    print(f"   -> ID Solicitud: #{solicitud.id}")
    print(f"   -> Código Viaje: {solicitud.codigo_viaje}")
    print(f"   -> Vehículo:     {vehiculo.placa} ({vehiculo.marca})")
    print(f"   -> Conductor:    {chofer.nombre}")
    print(f"   -> Kilómetros de Salida: {solicitud.km_salida} km")

if __name__ == '__main__':
    main()
