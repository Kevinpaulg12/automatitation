from datetime import date
from django.db.models import F
from ..models import Vehiculo


class FlotaService:
    """Servicio para gestionar la lógica de negocio de la flota vehicular"""
    
    @staticmethod
    def registrar_mantenimiento(vehiculo_id, km_actual, notas=''):
        """
        Registra un mantenimiento completado para un vehículo.
        Actualiza km_ultimo_mantenimiento y cambia estado a DISPONIBLE.
        
        Args:
            vehiculo_id: ID del vehículo
            km_actual: Kilometraje actual al momento del mantenimiento
            notas: Notas adicionales del mantenimiento
            
        Returns:
            tuple: (vehiculo, mensaje)
        """
        try:
            vehiculo = Vehiculo.objects.get(id=vehiculo_id)
        except Vehiculo.DoesNotExist:
            return None, "Vehículo no encontrado"
        
        vehiculo.km_ultimo_mantenimiento = km_actual
        vehiculo.fecha_ultimo_mantenimiento = date.today()
        vehiculo.estado_vehiculo = 'DISPONIBLE'
        
        if notas:
            vehiculo.notas_mantenimiento = notas
        
        vehiculo.save()
        
        return vehiculo, f"Mantenimiento registrado. Próximo mantenimiento en {km_actual + 5000} km"
    
    @staticmethod
    def reportar_problema(vehiculo_id, estado, notas):
        """
        Reporta un problema con el vehículo y cambia su estado.
        
        Args:
            vehiculo_id: ID del vehículo
            estado: Nuevo estado (EN_MANTENIMIENTO o FUERA_SERVICIO)
            notas: Descripción del problema
            
        Returns:
            tuple: (vehiculo, mensaje)
        """
        estados_validos = ['EN_MANTENIMIENTO', 'FUERA_SERVICIO']
        
        if estado not in estados_validos:
            return None, f"Estado no válido. Use: {', '.join(estados_validos)}"
        
        try:
            vehiculo = Vehiculo.objects.get(id=vehiculo_id)
        except Vehiculo.DoesNotExist:
            return None, "Vehículo no encontrado"
        
        vehiculo.estado_vehiculo = estado
        vehiculo.notas_mantenimiento = notas
        vehiculo.save()
        
        estado_display = dict(Vehiculo.ESTADOS_VEHICULO).get(estado, estado)
        return vehiculo, f"Vehículo marcado como: {estado_display}"
    
    @staticmethod
    def agregar_nota(vehiculo_id, nota_adicional):
        """
        Agrega una nota al vehículo sin cambiar su estado.
        
        Args:
            vehiculo_id: ID del vehículo
            nota_adicional: Nota a agregar
            
        Returns:
            tuple: (vehiculo, mensaje)
        """
        try:
            vehiculo = Vehiculo.objects.get(id=vehiculo_id)
        except Vehiculo.DoesNotExist:
            return None, "Vehículo no encontrado"
        
        notas_actuales = vehiculo.notas_mantenimiento or ''
        from datetime import date
        fecha_actual = date.today().strftime('%d/%m/%Y')
        
        nueva_nota = f"[{fecha_actual}] {nota_adicional}"
        
        if notas_actuales:
            vehiculo.notas_mantenimiento = f"{notas_actuales}\n{nueva_nota}"
        else:
            vehiculo.notas_mantenimiento = nueva_nota
        
        vehiculo.save()
        
        return vehiculo, "Nota agregada correctamente"
    
    @staticmethod
    def get_estado_vehiculo(vehiculo):
        """
        Obtiene el estado visual del vehículo para mostrar en templates.
        
        Args:
            vehiculo: Instancia de Vehiculo
            
        Returns:
            dict con informacion del estado
        """
        if vehiculo.estado_vehiculo != 'DISPONIBLE':
            estado_info = {
                'estado': vehiculo.estado_vehiculo,
                'display': dict(Vehiculo.ESTADOS_VEHICULO).get(vehiculo.estado_vehiculo),
                'color': 'yellow' if vehiculo.estado_vehiculo == 'EN_MANTENIMIENTO' else 'red',
                'icono': 'fa-wrench' if vehiculo.estado_vehiculo == 'EN_MANTENIMIENTO' else 'fa-exclamation-triangle'
            }
        elif vehiculo.en_uso:
            estado_info = {
                'estado': 'EN_USO',
                'display': 'En Gira',
                'color': 'blue',
                'icono': 'fa-car'
            }
        else:
            estado_info = {
                'estado': 'DISPONIBLE',
                'display': 'Disponible',
                'color': 'green',
                'icono': 'fa-check-circle'
            }
        
        return estado_info
    
    @staticmethod
    def get_vehiculos_por_estado():
        """
        Obtiene conteo de vehículos por estado.
        
        Returns:
            dict con conteos
        """
        disponibles_totales = Vehiculo.objects.filter(estado_vehiculo='DISPONIBLE').count()
        en_mantenimiento = Vehiculo.objects.filter(estado_vehiculo='EN_MANTENIMIENTO').count()
        fuera_servicio = Vehiculo.objects.filter(estado_vehiculo='FUERA_SERVICIO').count()
        
        disponibles = Vehiculo.objects.filter(
            estado_vehiculo='DISPONIBLE'
        ).exclude(
            solicitud_set__estado='EN_CURSO'
        ).count()
        
        en_gira = disponibles_totales - disponibles
        
        return {
            'disponibles': disponibles,
            'en_gira': en_gira,
            'en_mantenimiento': en_mantenimiento,
            'fuera_servicio': fuera_servicio,
            'criticos': Vehiculo.objects.annotate(
                diff_km=F('km_actual') - F('km_ultimo_mantenimiento')
            ).filter(diff_km__gte=5000).count(),
        }
    
    @staticmethod
    def get_vehiculos_para_mantenimiento():
        """
        Obtiene todos los vehículos con información de mantenimiento.
        
        Returns:
            QuerySet de Vehiculo con anotaciones
        """
        from django.db.models import ExpressionWrapper, IntegerField
        return Vehiculo.objects.annotate(
            diff_km=ExpressionWrapper(
                F('km_actual') - F('km_ultimo_mantenimiento'),
                output_field=IntegerField()
            )
        ).select_related('chofer_custodio')
    
    @staticmethod
    def marcar_disponible(vehiculo_id):
        """
        Marca un vehículo como disponible manualmente.
        
        Args:
            vehiculo_id: ID del vehículo
            
        Returns:
            tuple: (vehiculo, mensaje)
        """
        try:
            vehiculo = Vehiculo.objects.get(id=vehiculo_id)
        except Vehiculo.DoesNotExist:
            return None, "Vehículo no encontrado"
        
        vehiculo.estado_vehiculo = 'DISPONIBLE'
        vehiculo.save()
        
        return vehiculo, "Vehículo marcado como disponible"
