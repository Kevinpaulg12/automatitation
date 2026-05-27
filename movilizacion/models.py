from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from datetime import timedelta

# 1. Gestión de Identidad y Roles
class Usuario(AbstractUser):
    ROLES = [
        ('SOLICITANTE', 'Solicitante'),
        ('ADMIN', 'Administrador/Aprobador'),
        ('CHOFER', 'Conductor'),
        ('MANTENIMIENTO', 'Especialista de Mantenimiento'),
    ]
    rol = models.CharField(max_length=20, choices=ROLES, default='SOLICITANTE')
    unidad = models.CharField(max_length=100, blank=True, null=True, help_text="Ej: Rectorado, FACI, etc.")
    
    def get_tipo_display_rol(self):
        return dict(self.ROLES).get(self.rol, self.rol)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.rol == 'CHOFER':
            from .models import Chofer
            chofer, created = Chofer.objects.get_or_create(usuario=self)
            
            # Sincronizar de forma automática los campos del chofer
            nombre_completo = f"{self.first_name} {self.last_name}".strip()
            chofer.nombre = nombre_completo or self.username
            chofer.cedula = self.username
            if not chofer.licencia or chofer.licencia == "No especificada":
                chofer.licencia = "B"
            chofer.save()
        else:
            from .models import Chofer
            Chofer.objects.filter(usuario=self).update(usuario=None)

# 2. Gestión de Personal Operativo
class Chofer(models.Model):
    usuario = models.OneToOneField(
        'Usuario',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='chofer_profile'
    )
    nombre = models.CharField(max_length=100)
    cedula = models.CharField(max_length=10, unique=True)
    licencia = models.CharField(max_length=20)

    def __str__(self):
        return self.nombre

# 3. Gestión de Activos (Vehículos)
class Vehiculo(models.Model):
    TIPOS_VEHICULO = [
        ('LIVIANO', 'Liviano (Automóvil/Camioneta)'),
        ('PESADO', 'Pesado (Bus/Camión)'),
    ]
    
    ESTADOS_VEHICULO = [
        ('DISPONIBLE', 'Disponible'),
        ('EN_MANTENIMIENTO', 'En Mantenimiento'),
        ('FUERA_SERVICIO', 'Fuera de Servicio'),
    ]
    
    placa = models.CharField(max_length=8, unique=True)
    marca = models.CharField(max_length=50)
    modelo = models.CharField(max_length=50)
    tipo = models.CharField(max_length=10, choices=TIPOS_VEHICULO, default='LIVIANO')
    chofer_custodio = models.ForeignKey(
        Chofer, on_delete=models.SET_NULL, null=True, blank=True, 
        related_name='vehiculos_custodiados'
    )
    km_actual = models.PositiveIntegerField(default=0)
    km_ultimo_mantenimiento = models.PositiveIntegerField(default=0)
    
    estado_vehiculo = models.CharField(
        max_length=20, 
        choices=ESTADOS_VEHICULO, 
        default='DISPONIBLE'
    )
    fecha_ultimo_mantenimiento = models.DateField(null=True, blank=True)
    notas_mantenimiento = models.TextField(blank=True)

    @property
    def alerta_mantenimiento(self):
        """Verifica si el vehículo necesita mantenimiento basado en km"""
        diferencia = self.km_actual - self.km_ultimo_mantenimiento
        if diferencia >= 5000: return "🔴 CRÍTICO"
        if diferencia >= 4500: return "🟡 PREVENTIVO"
        return "🟢 OK"
    
    @property
    def diferencia_km(self):
        """Diferencia entre km actual y último mantenimiento"""
        return self.km_actual - self.km_ultimo_mantenimiento

    def __str__(self):
        return f"{self.placa} - {self.modelo} ({self.get_tipo_display()})"

    @property
    def en_uso(self):
        """Verifica si el vehículo está actualmente en un viaje (estado EN_CURSO)"""
        return self.solicitud_set.filter(estado='EN_CURSO').exists()
    
    @property
    def estado_disponibilidad(self):
        """Retorna el estado de disponibilidad del vehículo"""
        if self.estado_vehiculo != 'DISPONIBLE':
            return self.estado_vehiculo
        if self.en_uso:
            return 'EN_USO'
        return 'DISPONIBLE'

# 4. Núcleo del Sistema: Solicitudes y Movilización
class Solicitud(models.Model):
    ESTADOS = [
        ('PENDIENTE', 'Pendiente'),
        ('EN_REVISIÓN', 'En Revisión (Trámite CGE)'),
        ('APROBADO', 'Aprobado'),
        ('EN_CURSO', 'En Curso'),   # Vehículo fuera de la institución
        ('FINALIZADO', 'Finalizado'), # Viaje cerrado y KM actualizado
        ('RECHAZADO', 'Rechazado'),
    ]
    
    TIPOS_VEHICULO_SOLICITUD = [
        ('LIVIANO', 'Vehículo Liviano'),
        ('PESADO', 'Vehículo Pesado (Bus/Transporte Masivo)'),
    ]

    # Relaciones
    usuario_solicitante = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='mis_solicitudes')
    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.SET_NULL, null=True, blank=True, related_name='solicitud_set')
    chofer = models.ForeignKey(Chofer, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Tiempos y Destino
    tipo_vehiculo = models.CharField(max_length=10, choices=TIPOS_VEHICULO_SOLICITUD, default='LIVIANO', verbose_name="Tipo de Vehículo Requerido")
    destino = models.CharField(max_length=255)
    motivo = models.TextField()
    num_pasajeros = models.PositiveIntegerField(default=1, verbose_name="Número de Pasajeros")
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    fecha_salida = models.DateTimeField()
    fecha_retorno_estimada = models.DateTimeField()
    
    # Protocolo Legal (Contraloría y Salvoconducto)
    codigo_contraloria = models.CharField(max_length=50, blank=True, null=True)
    archivo_salvoconducto = models.FileField(upload_to='salvoconductos/', blank=True, null=True)
    
    # Protocolo Financiero (Viáticos)
    nro_cur_financiero = models.CharField(max_length=20, blank=True, null=True, help_text="CUR para viajes con pernocta")
    
    # Gestión de Operaciones (Integración futura con Sheets)
    km_salida = models.PositiveIntegerField(null=True, blank=True)
    km_llegada = models.PositiveIntegerField(null=True, blank=True)
    
    # Gestión Administrativa
    estado = models.CharField(max_length=15, choices=ESTADOS, default='PENDIENTE')
    motivo_rechazo = models.TextField(null=True, blank=True)
    autorizacion_especial = models.BooleanField(default=False)
    justificacion_mantenimiento = models.TextField(blank=True, null=True)
    
    # Campos nuevos para flujo de kilómetros
    codigo_viaje = models.CharField(max_length=20, unique=True, blank=True, null=True)
    km_final_ingresado = models.PositiveIntegerField(null=True, blank=True)
    fecha_km_ingresado = models.DateTimeField(null=True, blank=True)
    chofer_ingreso_km = models.ForeignKey(
        'Usuario', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='km_ingresados'
    )

    # Lógica de Negocio Inyectada
    @property
    def requiere_viaticos(self):
        """Verifica si el viaje implica quedarse a dormir (pernocta)"""
        return self.fecha_retorno_estimada.date() > self.fecha_salida.date()

    @property
    def dias_duracion(self):
        """Calcula los días de comisión"""
        delta = self.fecha_retorno_estimada - self.fecha_salida
        return delta.days if delta.days > 0 else 1

    @property
    def alerta_antelacion(self):
        """Verifica si cumple la normativa de solicitar con al menos 3 días (72 horas) de anticipación"""
        if self.requiere_viaticos:
            diferencia_horas = (self.fecha_salida - self.fecha_solicitud).total_seconds() / 3600
            return diferencia_horas < 72
        return False
    
    @property
    def km_inicial(self):
        """Obtiene el km_inicial desde el vehículo o el último viaje finalizado"""
        if self.km_salida:
            return self.km_salida
        if self.vehiculo:
            return self.vehiculo.km_actual
        return 0
    
    @property
    def km_recorrido(self):
        """Calcula el km recorrido si ya tiene km_final"""
        if self.km_final_ingresado and self.km_inicial:
            return self.km_final_ingresado - self.km_inicial
        return 0
    
    def save(self, *args, **kwargs):
        if not self.codigo_viaje:
            self.codigo_viaje = self.generar_codigo_viaje()
        super().save(*args, **kwargs)
    
    def generar_codigo_viaje(self):
        """Genera un código único para el viaje garantizando unicidad en base de datos"""
        import uuid
        from datetime import datetime
        prefix = datetime.now().strftime('%Y%m%d')
        while True:
            unique = str(uuid.uuid4())[:6].upper()
            codigo = f"MOV-{prefix}-{unique}"
            if not Solicitud.objects.filter(codigo_viaje=codigo).exists():
                return codigo
    
    @property
    def esta_en_fecha_curso(self):
        """Verifica si la fecha actual está dentro del rango del viaje"""
        from django.utils import timezone
        ahora = timezone.now()
        return self.fecha_salida <= ahora <= self.fecha_retorno_estimada
    
    @property
    def debe_estar_en_curso(self):
        """Verifica si debería estar en curso según fechas"""
        from django.utils import timezone
        ahora = timezone.now()
        return self.estado == 'APROBADO' and self.fecha_salida <= ahora

    def __str__(self):
        return f"Solicitud #{self.id} - {self.destino}"