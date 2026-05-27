from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone

from movilizacion.models import Solicitud, Vehiculo
from movilizacion.services import SolicitudService, FlotaService
from movilizacion.api.serializers import (
    SolicitudSerializer, SolicitudCreateSerializer,
    VehiculoSerializer, KmFinalSerializer, MantenimientoSerializer
)


class SolicitudViewSet(viewsets.ModelViewSet):
    queryset = Solicitud.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SolicitudCreateSerializer
        return SolicitudSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        estado = self.request.query_params.get('estado')
        if estado:
            queryset = queryset.filter(estado=estado)
        
        fecha = self.request.query_params.get('fecha')
        if fecha:
            queryset = queryset.filter(fecha_salida__date=fecha)
        
        vehiculo_id = self.request.query_params.get('vehiculo')
        if vehiculo_id:
            queryset = queryset.filter(vehiculo_id=vehiculo_id)
        
        return queryset.select_related(
            'vehiculo', 'chofer', 'usuario_solicitante'
        ).order_by('-fecha_salida')
    
    @action(detail=True, methods=['patch'])
    def registrar_km(self, request, pk=None):
        """API para que el conductor registre el km final de un viaje"""
        solicitud = self.get_object()
        
        if request.user.rol != 'CHOFER':
            return Response(
                {'error': 'Solo conductores pueden registrar km'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = KmFinalSerializer(data=request.data, context={'solicitud': solicitud})
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        solicitud_obj, mensaje = SolicitudService.registrar_km_final(
            pk, 
            serializer.validated_data['km_final'],
            request.user
        )
        
        if solicitud_obj is None:
            return Response({'error': mensaje}, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'mensaje': mensaje,
            'solicitud': SolicitudSerializer(solicitud_obj).data
        })
    
    @action(detail=False, methods=['get'])
    def para_conductor(self, request):
        """Obtiene viajes asignados al conductor actual"""
        if request.user.rol != 'CHOFER':
            return Response(
                {'error': 'Acceso solo para conductores'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        from movilizacion.models import Chofer
        try:
            chofer = request.user.chofer_profile
        except AttributeError:
            chofer = None
            
        if not chofer:
            chofer = Chofer.objects.filter(cedula=request.user.username).first()
            
        if not chofer:
            return Response(
                {'error': 'No tiene un registro de conductor asociado. Contacte al administrador.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        viajes = SolicitudService.get_viajes_para_conductor(chofer.id)
        
        serializer = SolicitudSerializer(viajes, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def en_curso(self, request):
        """Obtiene viajes actualmente en curso"""
        SolicitudService.actualizar_estados_automaticos()
        
        viajes = Solicitud.objects.filter(
            estado='EN_CURSO'
        ).select_related('vehiculo', 'chofer', 'usuario_solicitante')
        
        serializer = SolicitudSerializer(viajes, many=True)
        return Response(serializer.data)


class VehiculoViewSet(viewsets.ModelViewSet):
    queryset = Vehiculo.objects.all()
    serializer_class = VehiculoSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        estado = self.request.query_params.get('estado_vehiculo')
        if estado:
            queryset = queryset.filter(estado_vehiculo=estado)
        
        tipo = self.request.query_params.get('tipo')
        if tipo:
            queryset = queryset.filter(tipo=tipo)
        
        return queryset.annotate(
            diff_km=F('km_actual') - F('km_ultimo_mantenimiento')
        ).select_related('chofer_custodio')
    
    @action(detail=True, methods=['patch'])
    def mantenimiento(self, request, pk=None):
        """Registra mantenimiento para un vehículo"""
        vehiculo = self.get_object()
        
        if request.user.rol not in ['ADMIN', 'MANTENIMIENTO']:
            return Response(
                {'error': 'Solo administradores o personal de mantenimiento pueden registrar mantenimientos'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = MantenimientoSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        vehiculo_obj, mensaje = FlotaService.registrar_mantenimiento(
            pk,
            serializer.validated_data['km_actual'],
            serializer.validated_data.get('notas', '')
        )
        
        if vehiculo_obj is None:
            return Response({'error': mensaje}, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'mensaje': mensaje,
            'vehiculo': VehiculoSerializer(vehiculo_obj).data
        })
    
    @action(detail=True, methods=['patch'])
    def problema(self, request, pk=None):
        """Reporta un problema con el vehículo"""
        vehiculo = self.get_object()
        
        if request.user.rol not in ['ADMIN', 'MANTENIMIENTO', 'CHOFER']:
            return Response(
                {'error': 'No tiene permisos para reportar problemas'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        estado = request.data.get('estado')
        notas = request.data.get('notas', '')
        
        vehiculo_obj, mensaje = FlotaService.reportar_problema(pk, estado, notas)
        
        if vehiculo_obj is None:
            return Response({'error': mensaje}, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'mensaje': mensaje,
            'vehiculo': VehiculoSerializer(vehiculo_obj).data
        })
    
    @action(detail=False, methods=['get'])
    def flota_completa(self, request):
        """Obtiene todos los vehículos con información de flota"""
        vehiculos = FlotaService.get_vehiculos_para_mantenimiento()
        serializer = VehiculoSerializer(vehiculos, many=True)
        return Response(serializer.data)
