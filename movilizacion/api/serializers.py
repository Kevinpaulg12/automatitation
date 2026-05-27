from rest_framework import serializers
from movilizacion.models import Solicitud, Vehiculo, Usuario, Chofer


class ChoferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chofer
        fields = ['id', 'nombre', 'cedula', 'licencia']


class VehiculoSerializer(serializers.ModelSerializer):
    chofer_custodio_nombre = serializers.CharField(source='chofer_custodio.nombre', read_only=True)
    alerta_mantenimiento = serializers.CharField(read_only=True)
    estado_disponibilidad = serializers.CharField(read_only=True)
    diferencia_km = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Vehiculo
        fields = [
            'id', 'placa', 'marca', 'modelo', 'tipo', 
            'chofer_custodio', 'chofer_custodio_nombre',
            'km_actual', 'km_ultimo_mantenimiento',
            'estado_vehiculo', 'fecha_ultimo_mantenimiento', 
            'notas_mantenimiento', 'alerta_mantenimiento', 
            'estado_disponibilidad', 'diferencia_km'
        ]


class UsuarioSerializer(serializers.ModelSerializer):
    rol_display = serializers.CharField(source='get_tipo_display_rol', read_only=True)
    
    class Meta:
        model = Usuario
        fields = ['id', 'username', 'first_name', 'last_name', 'email', 'unidad', 'rol', 'rol_display']


class SolicitudSerializer(serializers.ModelSerializer):
    vehiculo_placa = serializers.CharField(source='vehiculo.placa', read_only=True)
    chofer_nombre = serializers.CharField(source='chofer.nombre', read_only=True)
    solicitante_nombre = serializers.CharField(source='usuario_solicitante.get_full_name', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    tipo_vehiculo_display = serializers.CharField(source='get_tipo_vehiculo_display', read_only=True)
    km_inicial = serializers.IntegerField(read_only=True)
    km_recorrido = serializers.IntegerField(read_only=True)
    requiere_viaticos = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Solicitud
        fields = [
            'id', 'codigo_viaje', 'usuario_solicitante', 'solicitante_nombre',
            'vehiculo', 'vehiculo_placa', 'chofer', 'chofer_nombre',
            'tipo_vehiculo', 'tipo_vehiculo_display',
            'destino', 'motivo', 'num_pasajeros',
            'fecha_solicitud', 'fecha_salida', 'fecha_retorno_estimada',
            'codigo_contraloria', 'archivo_salvoconducto',
            'nro_cur_financiero',
            'km_salida', 'km_llegada', 'km_inicial', 'km_recorrido',
            'km_final_ingresado', 'fecha_km_ingresado',
            'estado', 'estado_display',
            'motivo_rechazo', 'autorizacion_especial', 'justificacion_mantenimiento',
            'requiere_viaticos'
        ]
        read_only_fields = [
            'codigo_viaje', 'fecha_solicitud', 'km_salida', 'km_llegada',
            'km_final_ingresado', 'fecha_km_ingresado', 'chofer_ingreso_km'
        ]


class SolicitudCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Solicitud
        fields = [
            'tipo_vehiculo', 'destino', 'motivo', 'num_pasajeros',
            'fecha_salida', 'fecha_retorno_estimada'
        ]


class KmFinalSerializer(serializers.Serializer):
    km_final = serializers.IntegerField(min_value=1)
    
    def validate_km_final(self, value):
        solicitud = self.context.get('solicitud')
        if solicitud:
            if value < solicitud.km_inicial:
                raise serializers.ValidationError(
                    f"El km final ({value}) no puede ser menor al km inicial ({solicitud.km_inicial})"
                )
        return value


class MantenimientoSerializer(serializers.Serializer):
    km_actual = serializers.IntegerField(min_value=0)
    notas = serializers.CharField(required=False, allow_blank=True, default='')
