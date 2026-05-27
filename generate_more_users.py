import os
import django

# Ensure django is setup if run standalone
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
try:
    django.setup()
except Exception:
    pass

from movilizacion.models import Usuario, Chofer, Vehiculo
from django.contrib.auth.hashers import make_password

def generate_more_users():
    roles = [
        # Solicitantes en diferentes áreas (unidades)
        ('solicitante_rectorado', 'SOLICITANTE', 'Ana Rectorado', 'rectorado@test.com', 'Rectorado'),
        ('solicitante_faci', 'SOLICITANTE', 'Carlos Ciencias', 'ciencias@test.com', 'FACI'),
        ('solicitante_finanzas', 'SOLICITANTE', 'Diana Finanzas', 'finanzas@test.com', 'Departamento de Finanzas'),
        
        # Más administradores/aprobadores
        ('admin2', 'ADMIN', 'Segundo Admin', 'admin2@test.com', 'Dirección General'),
        
        # Más especialistas de mantenimiento
        ('mantenimiento2', 'MANTENIMIENTO', 'Luis Mecánico', 'mecanico@test.com', 'Taller Automotriz'),
        
        # Más choferes
        ('chofer2', 'CHOFER', 'Pedro Conductor', 'chofer2@test.com', 'Logística'),
        ('chofer3', 'CHOFER', 'Raul Viajes', 'chofer3@test.com', 'Logística'),
    ]

    for username, role, name, email, unidad in roles:
        if not Usuario.objects.filter(username=username).exists():
            # Crear usuario
            user = Usuario.objects.create(
                username=username,
                email=email,
                rol=role,
                first_name=name.split()[0],
                last_name=name.split()[1] if len(name.split()) > 1 else '',
                password=make_password('testpassword123'),
                is_staff=(role == 'ADMIN'),
                is_superuser=(role == 'ADMIN'),
                unidad=unidad
            )
            print(f"Creado usuario {username} - Rol: {role} - Unidad: {unidad}")
            
            # Si el rol es CHOFER, asegurar que tiene su perfil y su vehículo
            if role == 'CHOFER':
                # Crear perfil chofer
                chofer_perfil, created = Chofer.objects.get_or_create(
                    cedula=username,
                    defaults={'nombre': name, 'licencia': 'B'}
                )
                
                # Asignar a un vehículo disponible si no tiene
                if not Vehiculo.objects.filter(chofer_custodio=chofer_perfil).exists():
                    v = Vehiculo.objects.filter(chofer_custodio__isnull=True).first()
                    if v:
                        v.chofer_custodio = chofer_perfil
                        v.save()
                        print(f"  -> Asignado al vehículo {v.placa}")
                    else:
                        print("  -> No hay vehículos libres para asignar a este chofer.")
        else:
            print(f"El usuario {username} ya existe.")

if __name__ == '__main__':
    generate_more_users()
