import os
import django
from datetime import datetime, timedelta
from django.utils import timezone

# Configurar el entorno de Django para el script independiente
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from movilizacion.models import Usuario, Chofer, Vehiculo, Solicitud

def seed():
    print("[Semilla] Iniciando el sembrado de datos de desarrollo...")
    
    # 1. Crear el Superusuario principal
    print("[Semilla] Creando superusuario 'admin'...")
    if not Usuario.objects.filter(username='admin').exists():
        admin_su = Usuario.objects.create_superuser(
            username='admin',
            email='admin@unemi.edu.ec',
            password='Redimi2.',
            first_name='Administrador',
            last_name='Principal',
            rol='ADMIN',
            unidad='Dirección de Transporte'
        )
        print("   -> Superusuario 'admin' creado exitosamente.")
    else:
        print("   -> El usuario 'admin' ya existe.")

    # 2. Crear los usuarios de prueba solicitados por rol (todos con contraseña 'Redimi2.')
    contrasena_comun = 'Redimi2.'
    
    roles_usuarios = [
        {
            'username': 'admin1',
            'email': 'admin1@unemi.edu.ec',
            'first_name': 'Admin',
            'last_name': 'Uno',
            'rol': 'ADMIN',
            'unidad': 'Servicios Generales'
        },
        {
            'username': 'solicitante1',
            'email': 'solicitante1@unemi.edu.ec',
            'first_name': 'Solicitante',
            'last_name': 'Uno',
            'rol': 'SOLICITANTE',
            'unidad': 'FACI (Facultad de Ingeniería)'
        },
        {
            'username': 'conductor1',
            'email': 'conductor1@unemi.edu.ec',
            'first_name': 'Conductor',
            'last_name': 'Uno',
            'rol': 'CHOFER',
            'unidad': 'Transportes'
        },
        {
            'username': 'experto1',
            'email': 'experto1@unemi.edu.ec',
            'first_name': 'Experto',
            'last_name': 'Mantenimiento',
            'rol': 'MANTENIMIENTO',
            'unidad': 'Talleres UNEMI'
        }
    ]

    print("[Semilla] Creando usuarios para cada rol...")
    usuarios_creados = {}
    for datos in roles_usuarios:
        if not Usuario.objects.filter(username=datos['username']).exists():
            usr = Usuario.objects.create_user(
                username=datos['username'],
                email=datos['email'],
                password=contrasena_comun,
                first_name=datos['first_name'],
                last_name=datos['last_name'],
                rol=datos['rol'],
                unidad=datos['unidad']
            )
            usuarios_creados[datos['username']] = usr
            print(f"   -> Usuario '{datos['username']}' ({datos['rol']}) creado.")
        else:
            usr = Usuario.objects.get(username=datos['username'])
            usuarios_creados[datos['username']] = usr
            print(f"   -> El usuario '{datos['username']}' ya existe.")

    # 3. Obtener o verificar los perfiles de Chofer generados automáticamente
    print("[Semilla] Verificando perfiles de conductor...")
    usr_conductor = usuarios_creados['conductor1']
    try:
        chofer1 = usr_conductor.chofer_profile
        chofer1.licencia = 'tipo E'
        chofer1.save()
        print(f"   -> Perfil de Chofer para '{usr_conductor.username}' verificado y actualizado con licencia 'tipo E'.")
    except Exception as e:
        chofer1, created = Chofer.objects.get_or_create(
            usuario=usr_conductor,
            defaults={
                'nombre': f"{usr_conductor.first_name} {usr_conductor.last_name}",
                'cedula': usr_conductor.username,
                'licencia': 'tipo E'
            }
        )
        print(f"   -> Perfil creado por fallback: {chofer1.nombre}")

    # 4. Crear flota de Vehículos
    print("[Semilla] Creando flota de vehículos de prueba...")
    v_liviano, created = Vehiculo.objects.get_or_create(
        placa='PEI-1234',
        defaults={
            'marca': 'Toyota',
            'modelo': 'Hilux Double Cab 4x4',
            'tipo': 'LIVIANO',
            'chofer_custodio': chofer1,
            'km_actual': 12500,
            'km_ultimo_mantenimiento': 10000,
            'estado_vehiculo': 'DISPONIBLE'
        }
    )
    if created:
        print("   -> Vehículo liviano Hilux (PEI-1234) creado y asignado a Conductor Uno.")
    else:
        print("   -> El vehículo PEI-1234 ya existe.")

    v_pesado, created = Vehiculo.objects.get_or_create(
        placa='PEI-5678',
        defaults={
            'marca': 'Hino',
            'modelo': 'Bus GD Urbano',
            'tipo': 'PESADO',
            'chofer_custodio': None,
            'km_actual': 45800,
            'km_ultimo_mantenimiento': 45000,
            'estado_vehiculo': 'DISPONIBLE'
        }
    )
    if created:
        print("   -> Vehículo pesado Hino Bus (PEI-5678) creado.")
    else:
        print("   -> El vehículo PEI-5678 ya existe.")

    # 5. Crear Solicitudes y Viajes de prueba
    print("[Semilla] Creando solicitudes y viajes operacionales...")
    usr_solicitante = usuarios_creados['solicitante1']
    ahora = timezone.now()

    # Solicitud 1: Aprobada (Liviano, Hilux, Conductor Uno, saliendo mañana)
    s_aprobada = Solicitud.objects.create(
        usuario_solicitante=usr_solicitante,
        vehiculo=v_liviano,
        chofer=chofer1,
        tipo_vehiculo='LIVIANO',
        destino='Guayaquil - Centro de Convenciones',
        motivo='Asistencia de la delegación de FACI a la Feria Internacional de Tecnología.',
        num_pasajeros=3,
        fecha_salida=ahora + timedelta(days=1, hours=2),
        fecha_retorno_estimada=ahora + timedelta(days=1, hours=8),
        estado='APROBADO',
        codigo_contraloria='CGE-MOV-2026-987'
    )
    print(f"   -> Solicitud #{s_aprobada.id} APROBADA (Guayaquil) creada con codigo {s_aprobada.codigo_viaje}.")

    # Solicitud 2: Pendiente (Pesado, Bus, sin vehículo asignado aún)
    s_pendiente = Solicitud.objects.create(
        usuario_solicitante=usr_solicitante,
        tipo_vehiculo='PESADO',
        destino='Quito - Universidad Central',
        motivo='Transporte masivo de estudiantes de Ingeniería de Software para simposio nacional.',
        num_pasajeros=35,
        fecha_salida=ahora + timedelta(days=4),
        fecha_retorno_estimada=ahora + timedelta(days=6),
        estado='PENDIENTE'
    )
    print(f"   -> Solicitud #{s_pendiente.id} PENDIENTE (Quito) creada.")

    # Solicitud 3: Finalizada
    fecha_salida_finalizada = ahora - timedelta(days=3)
    fecha_retorno_finalizada = ahora - timedelta(days=2)
    s_finalizada = Solicitud.objects.create(
        usuario_solicitante=usr_solicitante,
        vehiculo=v_liviano,
        chofer=chofer1,
        tipo_vehiculo='LIVIANO',
        destino='Riobamba - Talleres de Vinculación',
        motivo='Monitoreo de proyectos de vinculación comunitaria UNEMI en Chimborazo.',
        num_pasajeros=4,
        fecha_salida=fecha_salida_finalizada,
        fecha_retorno_estimada=fecha_retorno_finalizada,
        estado='FINALIZADO',
        codigo_contraloria='CGE-MOV-2026-112',
        nro_cur_financiero='CUR-88741',
        km_salida=12000,
        km_llegada=12350,
        km_final_ingresado=12350,
        fecha_km_ingresado=fecha_retorno_finalizada + timedelta(minutes=30),
        chofer_ingreso_km=usr_conductor
    )
    print(f"   -> Solicitud #{s_finalizada.id} FINALIZADA (Riobamba) creada con pernocta, CUR y kilometros.")

    print("\n[Semilla] Sembrado de datos finalizado con exito!")
    print("RESUMEN DE ACCESO PARA PRUEBAS:")
    print("   -----------------------------------------------------")
    print("   SUPERUSUARIO ADMIN:    admin / Redimi2.  (ADMIN)")
    print("   USUARIO ADMIN:         admin1 / Redimi2. (ADMIN)")
    print("   USUARIO SOLICITANTE:   solicitante1 / Redimi2. (SOLICITANTE)")
    print("   USUARIO CONDUCTOR:     conductor1 / Redimi2. (CHOFER)")
    print("   USUARIO MANTENIMIENTO: experto1 / Redimi2. (MANTENIMIENTO)")
    print("   -----------------------------------------------------")

if __name__ == '__main__':
    seed()
