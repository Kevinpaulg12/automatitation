from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import Solicitud, Usuario, Vehiculo, Chofer

class SolicitudForm(forms.ModelForm):
    class Meta:
        model = Solicitud
        fields = ['tipo_vehiculo', 'destino', 'motivo', 'num_pasajeros', 'fecha_salida', 'fecha_retorno_estimada']
        widgets = {
            'tipo_vehiculo': forms.Select(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700'
            }),
            'destino': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700 placeholder-gray-400',
                'placeholder': 'Ej: Guayaquil, Centro de Convenciones...'
            }),
            'motivo': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700 placeholder-gray-400 min-h-[120px] resize-y',
                'placeholder': 'Describa detalladamente el propósito del viaje...'
            }),
            'num_pasajeros': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700',
                'min': '1',
                'placeholder': '1'
            }),
            'fecha_salida': forms.DateTimeInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700',
                'type': 'datetime-local'
            }),
            'fecha_retorno_estimada': forms.DateTimeInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700',
                'type': 'datetime-local'
            }),
        }
        labels = {
            'tipo_vehiculo': 'Tipo de Vehículo',
            'destino': 'Destino del Viaje',
            'motivo': 'Justificación Institucional',
            'num_pasajeros': 'Número de Pasajeros',
            'fecha_salida': 'Fecha de Salida',
            'fecha_retorno_estimada': 'Fecha de Retorno',
        }

    def clean(self):
        cleaned_data = super().clean()
        fecha_salida = cleaned_data.get('fecha_salida')
        fecha_retorno = cleaned_data.get('fecha_retorno_estimada')
        tipo_vehiculo_solicitado = cleaned_data.get('tipo_vehiculo')

        if not fecha_salida or not fecha_retorno:
            return cleaned_data

        if fecha_salida >= fecha_retorno:
            self.add_error('fecha_retorno_estimada', 'La fecha de retorno debe ser posterior a la de salida.')
            return cleaned_data

        # ============================================================
        # NUEVA VALIDACIÓN: REGLA DE LAS 15:30 (Logística)
        # ============================================================
        from django.utils import timezone
        import datetime
        
        ahora = timezone.localtime(timezone.now())
        # Hora de corte: 15:30
        hora_corte = datetime.time(15, 30)
        
        # Si ya pasó la hora de corte hoy...
        if ahora.time() > hora_corte:
            # ... y la solicitud es para mañana (o para hoy mismo que ya es tarde)
            limite_manana = ahora.date() + datetime.timedelta(days=1)
            fecha_salida_local = timezone.localtime(fecha_salida)
            
            if fecha_salida_local.date() <= limite_manana:
                raise forms.ValidationError(
                    f"⏰ CIERRE OPERATIVO 15:30: Por motivos de logística, las solicitudes para mañana (o para hoy) "
                    f"no pueden generarse después de las 15:30. Su solicitud puede que no sea revisada ni respondida a tiempo."
                )

        # Verificar disponibilidad de flota POR TIPO
        from django.db.models import Q
        
        # 1. Contar total de vehículos DEL TIPO SELECCIONADO
        # Si no se seleccionó tipo (e.g. error previo), no validar esto
        if not tipo_vehiculo_solicitado:
            return cleaned_data

        total_vehiculos_tipo = Vehiculo.objects.filter(tipo=tipo_vehiculo_solicitado).count()
        
        if total_vehiculos_tipo == 0:
             raise forms.ValidationError(
                f"No hay vehículos de tipo {dict(Solicitud.TIPOS_VEHICULO_SOLICITUD).get(tipo_vehiculo_solicitado, tipo_vehiculo_solicitado)} registrados en el sistema."
            )

        # 2. Buscar conflictos: Solicitudes aprobadas/en curso que se solapen con las fechas Y sean del mismo tipo
        # Solapamiento: (start1 < end2) and (end1 > start2)
        conflictos = Solicitud.objects.filter(
            estado__in=['APROBADO', 'EN_CURSO'],
            vehiculo__isnull=False,  # Solo cuentan los que ya tienen vehículo asignado
            vehiculo__tipo=tipo_vehiculo_solicitado # IMPORTANTE: Solo contar conflictos del mismo tipo
        ).filter(
            Q(fecha_salida__lt=fecha_retorno) & 
            Q(fecha_retorno_estimada__gt=fecha_salida)
        )

        # 3. Contar cuántos vehículos únicos están ocupados en este rango
        vehiculos_ocupados = conflictos.values('vehiculo').distinct().count()

        # 4. Verificar si hay cupo
        if vehiculos_ocupados >= total_vehiculos_tipo:
            nombre_tipo = dict(Solicitud.TIPOS_VEHICULO_SOLICITUD).get(tipo_vehiculo_solicitado, 'seleccionado')
            raise forms.ValidationError(
                f"🚫 SIN DISPONIBILIDAD ({nombre_tipo}): Para las fechas seleccionadas, "
                f"toda la flota de tipo {nombre_tipo} ({total_vehiculos_tipo} unidades) está ocupada. "
                f"Por favor cambie las fechas o intente con otro tipo de vehículo."
            )
        
        return cleaned_data

class RegistroUsuarioForm(UserCreationForm):
    rol = forms.ChoiceField(
        choices=[('', 'Seleccionar...'), ('SOLICITANTE', 'Solicitante')],
        widget=forms.Select(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700'}),
        label='Tipo de Usuario'
    )
    
    class Meta:
        model = Usuario
        fields = ['username', 'first_name', 'last_name', 'email', 'unidad', 'rol']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700 placeholder-gray-400'}),
            'first_name': forms.TextInput(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700 placeholder-gray-400'}),
            'last_name': forms.TextInput(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700 placeholder-gray-400'}),
            'email': forms.EmailInput(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700 placeholder-gray-400'}),
            'unidad': forms.TextInput(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700 placeholder-gray-400'}),
        }
    
    def clean_rol(self):
        rol = self.cleaned_data.get('rol')
        if not rol:
            raise forms.ValidationError('Debe seleccionar un tipo de usuario.')
        return rol


class ChoferForm(forms.ModelForm):
    class Meta:
        model = Chofer
        fields = ['nombre', 'cedula', 'licencia']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700'}),
            'cedula': forms.TextInput(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700'}),
            'licencia': forms.TextInput(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700'}),
        }


class AsignarChoferForm(forms.Form):
    chofer = forms.ModelChoiceField(
        queryset=Chofer.objects.all(),
        label='Seleccionar Conductor',
        widget=forms.Select(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700'})
    )

class CustomAuthenticationForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700 placeholder-gray-400', 'placeholder': 'Usuario'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'w-full px-4 py-3 rounded-xl border-2 border-gray-200 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 transition-all duration-200 outline-none bg-white font-medium text-gray-700 placeholder-gray-400', 'placeholder': 'Contraseña'}))

