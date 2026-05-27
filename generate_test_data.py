import os
import django
from django.utils import timezone
from datetime import timedelta

# Ensure django is setup if run standalone
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
try:
    django.setup()
except Exception:
    pass

from movilizacion.models import Usuario, Chofer, Vehiculo, Solicitud

def generate_data():
    # 1. Get base users
    try:
        solicitante = Usuario.objects.get(username='solicitante1')
        chofer_user = Usuario.objects.get(username='chofer1')
    except Usuario.DoesNotExist:
        print("Faltan usuarios base")
        return

    # 2. Get base chofer and vehiculo
    try:
        chofer_perfil = Chofer.objects.get(cedula='chofer1')
        vehiculo = Vehiculo.objects.filter(chofer_custodio=chofer_perfil).first()
        if not vehiculo:
            print("El chofer no tiene vehiculo asignado.")
            return
    except Exception as e:
        print("Falta perfil chofer o vehiculo:", e)
        return

    print(f"Usando Vehiculo {vehiculo.placa} y Chofer {chofer_perfil.nombre}")

    now = timezone.now()

    # 3. Crear solicitud PENDIENTE (Para que el Admin/Aprobador la vea)
    Solicitud.objects.create(
        usuario_solicitante=solicitante,
        destino='Oficinas Norte',
        motivo='Reunión de planificación',
        num_pasajeros=2,
        fecha_salida=now + timedelta(days=2),
        fecha_retorno_estimada=now + timedelta(days=2, hours=4),
        estado='PENDIENTE'
    )
    print("Creada solicitud PENDIENTE")

    # 4. Crear solicitud APROBADA (Para que el Chofer la vea como pendiente de iniciar/curso)
    Solicitud.objects.create(
        usuario_solicitante=solicitante,
        vehiculo=vehiculo,
        chofer=chofer_perfil,
        destino='Sucursal Sur',
        motivo='Supervisión de obras',
        num_pasajeros=1,
        fecha_salida=now + timedelta(hours=1),
        fecha_retorno_estimada=now + timedelta(hours=5),
        estado='APROBADO',
        codigo_contraloria='CGE-001-2026'
    )
    print("Creada solicitud APROBADA")

    # 5. Crear solicitud EN CURSO (Para que el Chofer la vea activa y pueda finalizarla/registrar km)
    Solicitud.objects.create(
        usuario_solicitante=solicitante,
        vehiculo=vehiculo,
        chofer=chofer_perfil,
        destino='Planta Industrial',
        motivo='Inspección técnica',
        num_pasajeros=3,
        fecha_salida=now - timedelta(hours=2),
        fecha_retorno_estimada=now + timedelta(hours=2),
        estado='EN_CURSO',
        codigo_contraloria='CGE-002-2026',
        km_salida=vehiculo.km_actual
    )
    print("Creada solicitud EN_CURSO")

    # 6. Crear solicitud FINALIZADA (Historial)
    Solicitud.objects.create(
        usuario_solicitante=solicitante,
        vehiculo=vehiculo,
        chofer=chofer_perfil,
        destino='Ministerio',
        motivo='Entrega de documentos',
        num_pasajeros=1,
        fecha_salida=now - timedelta(days=1, hours=5),
        fecha_retorno_estimada=now - timedelta(days=1, hours=1),
        estado='FINALIZADO',
        codigo_contraloria='CGE-000-2026',
        km_salida=vehiculo.km_actual - 50,
        km_llegada=vehiculo.km_actual,
        km_final_ingresado=vehiculo.km_actual,
        fecha_km_ingresado=now - timedelta(days=1),
        chofer_ingreso_km=chofer_user
    )
    print("Creada solicitud FINALIZADA")

    # 7. Aumentar KM a otro vehiculo para probar alerta de mantenimiento
    v_mantenimiento = Vehiculo.objects.exclude(id=vehiculo.id).first()
    if v_mantenimiento:
        v_mantenimiento.km_actual = 51000
        v_mantenimiento.km_ultimo_mantenimiento = 46000 # Diferencia 5000 -> CRITICO
        v_mantenimiento.save()
        print(f"Vehiculo {v_mantenimiento.placa} actualizado para mostrar alerta CRITICA de mantenimiento.")

if __name__ == '__main__':
    generate_data()
