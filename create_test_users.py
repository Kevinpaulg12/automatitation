from movilizacion.models import Usuario, Chofer, Vehiculo
from django.contrib.auth.hashers import make_password

def create_users():
    roles = [
        ('solicitante1', 'SOLICITANTE', 'Solicitante Uno', 'solicitante1@test.com'),
        ('admin1', 'ADMIN', 'Admin Uno', 'admin1@test.com'),
        ('chofer1', 'CHOFER', 'Chofer Uno', 'chofer1@test.com'),
        ('mantenimiento1', 'MANTENIMIENTO', 'Mantenimiento Uno', 'mantenimiento1@test.com'),
    ]

    for username, role, name, email in roles:
        if not Usuario.objects.filter(username=username).exists():
            user = Usuario.objects.create(
                username=username,
                email=email,
                rol=role,
                first_name=name.split()[0],
                last_name=name.split()[1],
                password=make_password('testpassword123'),
                is_staff=(role == 'ADMIN'),
                is_superuser=(role == 'ADMIN')
            )
            print(f'User {username} created with role {role}')
        else:
            print(f'User {username} already exists')

if __name__ == '__main__':
    create_users()
