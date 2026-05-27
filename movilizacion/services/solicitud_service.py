from django.utils import timezone
from datetime import timedelta
from django.db.models import F
from django.db.models.functions import TruncDate
from ..models import Solicitud, Vehiculo


class SolicitudService:
    """Servicio para gestionar la lógica de negocio de solicitudes"""
    
    @staticmethod
    def actualizar_estados_automaticos():
        """
        Actualiza automáticamente los estados de las solicitudes según las fechas.
        Se ejecuta en cada consulta al dashboard.
        
        Transiciones:
        - APROBADO → EN_CURSO (cuando llega la fecha de salida)
        - EN_CURSO → FINALIZADO (cuando pasa fecha retorno y tiene km_final)
        """
        ahora = timezone.now()
        
        en_curso_actualizados = Solicitud.objects.filter(
            estado='APROBADO',
            fecha_salida__lte=ahora
        ).exclude(
            vehiculo__estado_vehiculo='EN_MANTENIMIENTO'
        ).update(estado='EN_CURSO')
        
        finalizados_automaticos = Solicitud.objects.filter(
            estado='EN_CURSO',
            fecha_retorno_estimada__lt=ahora,
            km_final_ingresado__isnull=False
        ).update(estado='FINALIZADO')
        
        return {
            'en_curso_actualizados': en_curso_actualizados,
            'finalizados_automaticos': finalizados_automaticos
        }
    
    @staticmethod
    def registrar_km_final(solicitud_id, km_final, chofer_usuario):
        """
        Registra el km final de un viaje.
        El conductor registra km_final → Viaje se auto-finaliza.
        
        Args:
            solicitud_id: ID de la solicitud
            km_final: Kilometraje final del viaje
            chofer_usuario: Usuario conductor que registra
            
        Returns:
            tuple: (solicitud_actualizada, mensaje)
        """
        try:
            solicitud = Solicitud.objects.select_related('vehiculo').get(id=solicitud_id)
        except Solicitud.DoesNotExist:
            return None, "Solicitud no encontrada"
        
        if solicitud.estado == 'FINALIZADO':
            return None, "Este viaje ya fue finalizado"
        
        if solicitud.estado not in ['EN_CURSO', 'APROBADO']:
            return None, f"No se puede registrar km en estado: {solicitud.get_estado_display()}"
        
        if km_final <= 0:
            return None, "El km final debe ser mayor a 0"
        
        km_inicial = solicitud.km_inicial
        
        if km_final < km_inicial:
            return None, f"El km final ({km_final}) no puede ser menor al km inicial ({km_inicial})"
        
        solicitud.km_llegada = km_final
        solicitud.km_final_ingresado = km_final
        solicitud.fecha_km_ingresado = timezone.now()
        solicitud.chofer_ingreso_km = chofer_usuario
        solicitud.estado = 'FINALIZADO'
        solicitud.save()
        
        if solicitud.vehiculo:
            solicitud.vehiculo.km_actual = km_final
            solicitud.vehiculo.save()
        
        return solicitud, f"Km final registrado: {km_final} km. Viaje #{solicitud.id} finalizado."
    
    @staticmethod
    def get_viajes_para_conductor(chofer_custodio_id):
        """
        Obtiene los viajes asignados a un conductor (basado en chofer_custodio del vehículo).
        
        Args:
            chofer_custodio_id: ID del chofer custodia
            
        Returns:
            QuerySet de solicitudes
        """
        return Solicitud.objects.filter(
            vehiculo__chofer_custodio_id=chofer_custodio_id,
            estado__in=['APROBADO', 'EN_CURSO']
        ).select_related('vehiculo', 'usuario_solicitante').order_by('fecha_salida')
    
    @staticmethod
    def puede_cambiar_estado(solicitud, nuevo_estado):
        """
        Verifica si un usuario puede cambiar el estado de una solicitud.
        
        Args:
            solicitud: Instancia de Solicitud
            nuevo_estado: Nuevo estado desired
            
        Returns:
            tuple: (puede_cambiar, mensaje_error)
        """
        estados_permitidos = {
            'APROBADO': ['EN_CURSO', 'RECHAZADO', 'FINALIZADO'],
            'EN_CURSO': ['FINALIZADO'],
            'PENDIENTE': ['APROBADO', 'RECHAZADO'],
        }
        
        if solicitud.estado == 'FINALIZADO':
            return False, "No se puede cambiar el estado de un viaje finalizado"
        
        if solicitud.estado == 'RECHAZADO':
            return False, "No se puede cambiar el estado de un viaje rechazado"
        
        permitidos = estados_permitidos.get(solicitud.estado, [])
        if nuevo_estado not in permitidos:
            return False, f"No se puede cambiar de {solicitud.get_estado_display()} a {nuevo_estado}"
        
        return True, None
    
    @staticmethod
    def get_solicitudes_para_widgets():
        """
        Obtiene datos para los widgets del dashboard con consultas optimizadas.
        
        Returns:
            dict con listas y conteos para cada widget
        """
        ahora = timezone.now()
        hace_7_dias = ahora - timedelta(days=7)
        
        SolicitudService.actualizar_estados_automaticos()
        
        return {
            'en_curso': Solicitud.objects.filter(
                estado='EN_CURSO'
            ).select_related('vehiculo', 'chofer', 'usuario_solicitante'),
            
            'sin_salvoconducto': Solicitud.objects.filter(
                estado='APROBADO',
                codigo_contraloria__isnull=True,
                fecha_salida__gte=hace_7_dias
            ).exclude(
                fecha_retorno_estimada__lt=ahora
            ).order_by('fecha_salida'),
            
            'pendientes_viaticos': Solicitud.objects.filter(
                estado__in=['PENDIENTE', 'APROBADO'],
                nro_cur_financiero__isnull=True
            ).exclude(
                fecha_retorno_estimada__lt=ahora
            ).annotate(
                fecha_salida_date=TruncDate('fecha_salida'),
                fecha_retorno_date=TruncDate('fecha_retorno_estimada')
            ).filter(
                fecha_retorno_date__gt=F('fecha_salida_date')
            ).select_related('usuario_solicitante'),
            
            'flota_critica': Vehiculo.objects.annotate(
                diff_km=F('km_actual') - F('km_ultimo_mantenimiento')
            ).filter(
                diff_km__gte=5000
            ).select_related('chofer_custodio')
        }
