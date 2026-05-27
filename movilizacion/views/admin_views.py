from django.views.generic import ListView, UpdateView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required, user_passes_test
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q, F
from django.shortcuts import render
from datetime import datetime
from django.http import HttpResponse

from ..models import Solicitud, Vehiculo, Chofer, Usuario
from ..forms import SolicitudForm
from ..services import SolicitudService, FlotaService
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
import calendar


class AdminAccessMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.rol == 'ADMIN'
    
    def handle_no_permission(self):
        messages.error(self.request, "No tienes acceso a esta sección.")
        return redirect('movilizacion:home')


class PanelUnificadoAdminView(LoginRequiredMixin, AdminAccessMixin, TemplateView):
    template_name = 'movilizacion/panel_unificado.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        context['titulo_modulo'] = 'Panel de Control'
        context['modulo_activo'] = self.request.GET.get('modulo', 'dashboard')
        
        context['solicitudes'] = Solicitud.objects.select_related(
            'vehiculo', 'chofer', 'usuario_solicitante', 'vehiculo__chofer_custodio'
        ).all().order_by('-fecha_solicitud')[:20]
        
        context['stats_solicitudes'] = {
            'pendientes': Solicitud.objects.filter(estado='PENDIENTE').count(),
            'aprobados': Solicitud.objects.filter(estado='APROBADO').count(),
            'en_curso': Solicitud.objects.filter(estado='EN_CURSO').count(),
            'finalizados': Solicitud.objects.filter(estado='FINALIZADO').count(),
            'rechazados': Solicitud.objects.filter(estado='RECHAZADO').count(),
            'total': Solicitud.objects.count(),
        }
        
        context['vehiculos'] = Vehiculo.objects.select_related('chofer_custodio').all()
        context['stats_flota'] = FlotaService.get_vehiculos_por_estado()
        
        for vehiculo in context['vehiculos']:
            vehiculo.estado_info = FlotaService.get_estado_vehiculo(vehiculo)
        
        context['viajes_pendientes'] = Solicitud.objects.filter(
            estado='APROBADO'
        ).select_related('vehiculo', 'chofer', 'usuario_solicitante').order_by('fecha_salida')[:10]
        
        context['viajes_en_curso'] = Solicitud.objects.filter(
            estado='EN_CURSO'
        ).select_related('vehiculo', 'chofer', 'usuario_solicitante').order_by('fecha_salida')
        
        context['choferes'] = Chofer.objects.all()
        context['viajes_sin_km'] = Solicitud.objects.filter(
            estado='EN_CURSO',
            km_final_ingresado__isnull=True
        ).count()
        
        context['flota_critica'] = Vehiculo.objects.annotate(
            diff_km=F('km_actual') - F('km_ultimo_mantenimiento')
        ).filter(diff_km__gte=5000).select_related('chofer_custodio')
        
        for veh in context['flota_critica']:
            veh.diferencia_km = veh.diff_km
        
        return context


class AdminDashboardView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = Solicitud
    template_name = 'movilizacion/dashboard.html'
    context_object_name = 'solicitudes' 
    ordering = ['fecha_salida']

    def get_queryset(self):
        queryset = super().get_queryset()
        semana = self.request.GET.get('semana')
        fecha = self.request.GET.get('fecha')
        
        if fecha:
            queryset = queryset.filter(fecha_salida__date=fecha)
        elif semana:
            try:
                anio, num_semana = semana.split('-W')
                queryset = queryset.filter(
                    fecha_salida__year=anio,
                    fecha_salida__week=num_semana
                )
            except ValueError:
                pass
        else:
            today = datetime.now().date()
            queryset = queryset.filter(fecha_salida__date=today)
                
        queryset = queryset.select_related('vehiculo', 'chofer', 'usuario_solicitante', 'vehiculo__chofer_custodio')
                
        return queryset

    def test_func(self):
        return self.request.user.rol == 'ADMIN'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        semana = self.request.GET.get('semana')
        fecha = self.request.GET.get('fecha')
        
        if not semana and not fecha:
            fecha = datetime.now().date().strftime('%Y-%m-%d')
            
        context['semana_seleccionada'] = semana
        context['fecha_seleccionada'] = fecha
        
        widgets_data = SolicitudService.get_solicitudes_para_widgets()
        
        context['en_curso_count'] = widgets_data['en_curso'].count()
        context['en_curso_list'] = widgets_data['en_curso']
        
        context['sin_salvoconducto_count'] = widgets_data['sin_salvoconducto'].count()
        context['sin_salvoconducto_list'] = widgets_data['sin_salvoconducto']
        
        context['pendientes_viaticos_count'] = widgets_data['pendientes_viaticos'].count()
        context['pendientes_viaticos_list'] = widgets_data['pendientes_viaticos']
        
        context['flota_critica_count'] = widgets_data['flota_critica'].count()
        context['flota_critica_list'] = widgets_data['flota_critica']
        
        context['vehiculos'] = Vehiculo.objects.select_related('chofer_custodio').prefetch_related('solicitud_set').all()
        
        return context


class SolicitudGestionView(LoginRequiredMixin, AdminAccessMixin, UpdateView):
    model = Solicitud
    template_name = 'movilizacion/aprobar_form.html'
    fields = [
        'vehiculo', 'estado', 'autorizacion_especial', 'justificacion_mantenimiento',
        'codigo_contraloria', 'archivo_salvoconducto', 'nro_cur_financiero', 
        'km_salida', 'km_llegada', 'motivo_rechazo'
    ]
    success_url = reverse_lazy('movilizacion:dashboard')

    def form_valid(self, form):
        vehiculo = form.cleaned_data.get('vehiculo')
        estado = form.cleaned_data.get('estado')
        autorizado = form.cleaned_data.get('autorizacion_especial')
        justificacion = form.cleaned_data.get('justificacion_mantenimiento')
        motivo_rechazo = form.cleaned_data.get('motivo_rechazo')
        
        inicio_nuevo = self.object.fecha_salida
        fin_nuevo = self.object.fecha_retorno_estimada

        if estado == 'RECHAZADO':
            if not motivo_rechazo or len(motivo_rechazo.strip()) < 10:
                form.add_error('motivo_rechazo', 
                    'Para rechazar una solicitud debe ingresar una justificación de al menos 10 caracteres.')
                messages.error(
                    self.request,
                    "❌ Rechazo incompleto: Debe proporcionar un motivo válido."
                )
                return self.form_invalid(form)
            
            form.instance.vehiculo = None
            form.instance.chofer = None
            
            messages.warning(
                self.request, 
                f"⚠️ Solicitud #{self.object.id} rechazada. Se notificará al solicitante."
            )
            return super().form_valid(form)

        if estado == 'APROBADO' and vehiculo:
            if not inicio_nuevo or not fin_nuevo:
                form.add_error('vehiculo', 
                    'No se puede aprobar: faltan las fechas de salida o retorno.')
                messages.error(
                    self.request, 
                    "❌ Debe definir fecha de salida y retorno antes de aprobar."
                )
                return self.form_invalid(form)
            
            conflictos = Solicitud.objects.filter(
                vehiculo=vehiculo,
                estado__in=['APROBADO', 'EN_CURSO']
            ).exclude(
                id=self.object.id
            ).filter(
                Q(fecha_salida__lt=fin_nuevo) & 
                Q(fecha_retorno_estimada__gt=inicio_nuevo)
            )

            if conflictos.exists():
                viaje_conflicto = conflictos.first()
                fecha_inicio = viaje_conflicto.fecha_salida.strftime('%d/%m/%Y %H:%M')
                fecha_fin = viaje_conflicto.fecha_retorno_estimada.strftime('%d/%m/%Y %H:%M')
                
                form.add_error('vehiculo', 
                    f"🚫 EL VEHÍCULO YA ESTÁ OCUPADO: Choca con el viaje a "
                    f"{viaje_conflicto.destino} (Solicitud #{viaje_conflicto.id}) "
                    f"del {fecha_inicio} al {fecha_fin}."
                )
                
                messages.error(
                    self.request,
                    f"⚠️ CONFLICTO DE HORARIOS: El vehículo {vehiculo.placa} ya está "
                    f"asignado a otra solicitud en ese período. "
                    f"Total de conflictos: {conflictos.count()}"
                )
                
                return self.form_invalid(form)

        if estado == 'APROBADO' and vehiculo:
            if vehiculo.alerta_mantenimiento == "🔴 CRÍTICO":
                justificacion_limpia = justificacion.strip() if justificacion else ""
                
                errores = []
                
                if not autorizado:
                    form.add_error('autorizacion_especial', 
                        'Debe autorizar el uso de este vehículo en estado crítico.')
                    errores.append('autorización')
                
                if len(justificacion_limpia) < 15:
                    form.add_error('justificacion_mantenimiento', 
                        'La justificación debe tener al menos 15 caracteres y ser técnicamente detallada.')
                    errores.append('justificación')
                
                if errores:
                    messages.error(
                        self.request, 
                        f"⚠️ Vehículo en Estado Crítico: Falta {' y '.join(errores)}. "
                        "Este vehículo requiere autorización especial y justificación técnica."
                    )
                    return self.form_invalid(form)
        
        if vehiculo:
            form.instance.chofer = vehiculo.chofer_custodio
        else:
            form.instance.chofer = None
        
        mensaje_exito = f"✅ Solicitud #{self.object.id} actualizada correctamente."
        
        if estado == 'APROBADO':
            mensaje_exito += f" Estado: {estado}"
            if vehiculo:
                mensaje_exito += f" | Vehículo: {vehiculo.placa}"
        
        messages.success(self.request, mensaje_exito)
        
        return super().form_valid(form)

    def form_invalid(self, form):
        if not messages.get_messages(self.request):
            messages.error(
                self.request,
                "❌ Error al procesar el formulario. Por favor revise los campos marcados."
            )
        
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        solicitud_actual = self.object
        fecha_inicio = solicitud_actual.fecha_salida
        fecha_fin = solicitud_actual.fecha_retorno_estimada
        
        vehiculos_info = {}
        
        for vehiculo in Vehiculo.objects.select_related('chofer_custodio').all():
            nombre_responsable = vehiculo.chofer_custodio.nombre if vehiculo.chofer_custodio else "Sin Chofer"
            cedula_responsable = vehiculo.chofer_custodio.cedula if vehiculo.chofer_custodio else "N/A"
            
            ocupado = False
            viaje_conflicto = None
            
            if fecha_inicio and fecha_fin:
                conflictos = Solicitud.objects.filter(
                    vehiculo=vehiculo,
                    estado__in=['APROBADO', 'EN_CURSO']
                ).exclude(
                    id=solicitud_actual.id
                ).filter(
                    Q(fecha_salida__lt=fecha_fin) & 
                    Q(fecha_retorno_estimada__gt=fecha_inicio)
                )
                
                if conflictos.exists():
                    ocupado = True
                    viaje_conflicto = conflictos.first()
            
            vehiculos_info[vehiculo.id] = {
                'responsable': nombre_responsable,
                'cedula': cedula_responsable,
                'alerta': vehiculo.alerta_mantenimiento,
                'ocupado': ocupado,
                'conflicto': {
                    'destino': viaje_conflicto.destino,
                    'fecha_salida': viaje_conflicto.fecha_salida.strftime('%d/%m/%Y %H:%M'),
                    'fecha_retorno': viaje_conflicto.fecha_retorno_estimada.strftime('%d/%m/%Y %H:%M'),
                    'solicitud_id': viaje_conflicto.id
                } if viaje_conflicto else None
            }
        context['vehiculos'] = Vehiculo.objects.select_related('chofer_custodio').all()
        context['vehiculos_json'] = __import__('json').dumps(vehiculos_info)
        
        return context


@login_required
@user_passes_test(lambda u: u.rol == 'ADMIN')
def generar_orden_docx(request, solicitud_id):
    solicitud = get_object_or_404(Solicitud, id=solicitud_id)
    
    doc = Document()
    doc.add_heading('Orden de Movilización', 0)
    doc.add_paragraph(f'Solicitud: #{solicitud.id}')
    doc.add_paragraph(f'Código de Viaje: {solicitud.codigo_viaje or "N/A"}')
    doc.add_paragraph(f'Solicitante: {solicitud.usuario_solicitante.username}')
    doc.add_paragraph(f'Destino: {solicitud.destino}')
    doc.add_paragraph(f'Fecha: {solicitud.fecha_salida}')
    
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    response['Content-Disposition'] = f'attachment; filename=Orden_Movilizacion_{solicitud.id}.docx'
    
    doc.save(response)
    
    return response


class ReporteExcelView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    def test_func(self):
        return self.request.user.rol == 'ADMIN'

    def get(self, request, *args, **kwargs):
        tipo_reporte = request.GET.get('tipo', 'diario')
        fecha = request.GET.get('fecha')
        semana = request.GET.get('semana')
        mes = request.GET.get('mes')

        queryset = Solicitud.objects.select_related('vehiculo', 'chofer', 'usuario_solicitante').all()

        titulo_reporte = "REPORTE DE MOVILIZACIONES"
        nombre_archivo = "Reporte_Movilizacion"

        if tipo_reporte == 'diario' and fecha:
            queryset = queryset.filter(fecha_salida__date=fecha)
            titulo_reporte = f"REPORTE DIARIO - {fecha}"
            nombre_archivo = f"Reporte_Diario_{fecha}"
            
        elif tipo_reporte == 'semanal' and semana:
            try:
                anio, num_semana = semana.split('-W')
                queryset = queryset.filter(fecha_salida__year=anio, fecha_salida__week=num_semana)
                titulo_reporte = f"REPORTE SEMANAL - SEMANA {num_semana} DEL {anio}"
                nombre_archivo = f"Reporte_Semanal_{anio}_W{num_semana}"
            except ValueError:
                pass

        elif tipo_reporte == 'mensual' and mes:
            try:
                anio, mes_num = mes.split('-')
                queryset = queryset.filter(fecha_salida__year=anio, fecha_salida__month=mes_num)
                nombre_mes = calendar.month_name[int(mes_num)]
                meses_es = ['', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
                if 1 <= int(mes_num) <= 12:
                    nombre_mes = meses_es[int(mes_num)]
                
                titulo_reporte = f"REPORTE MENSUAL - {nombre_mes.upper()} {anio}"
                nombre_archivo = f"Reporte_Mensual_{anio}_{mes_num}"
            except ValueError:
                pass
        
        queryset = queryset.order_by('fecha_salida')

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Movilizaciones"

        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
        alignment_center = Alignment(horizontal="center", vertical="center")
        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))

        ws.merge_cells('A1:K1')
        cell = ws['A1']
        cell.value = titulo_reporte
        cell.font = Font(bold=True, size=14)
        cell.alignment = alignment_center

        headers = [
            "Semana", "Día", "Fecha Salida", "Hora Salida", "Retorno Estimado", "Solicitante", "Unidad",
            "Vehículo", "Conductor", "Destino", "Motivo", 
            "KM Salida", "KM Llegada", "Estado"
        ]
        
        ws.append([])
        ws.append(headers)

        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=3, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = alignment_center
            cell.border = thin_border

        dias_es = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']

        last_semana = None
        medium_border_top = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='medium'), bottom=Side(style='thin'))

        for s in queryset:
            semana_iso = s.fecha_salida.isocalendar()[1]
            anio_iso = s.fecha_salida.isocalendar()[0]
            semana_str = f"S{semana_iso}-{anio_iso}"
            
            dia_nombre = dias_es[s.fecha_salida.weekday()]
            
            nuevo_bloque_semana = False
            if last_semana is not None and semana_str != last_semana:
                nuevo_bloque_semana = True
            
            last_semana = semana_str

            f_salida = s.fecha_salida.strftime('%d/%m/%Y') if s.fecha_salida else "-"
            h_salida = s.fecha_salida.strftime('%H:%M') if s.fecha_salida else "-"
            f_retorno = s.fecha_retorno_estimada.strftime('%d/%m/%Y %H:%M') if s.fecha_retorno_estimada else "-"
            
            nombre_chofer = "N/A"
            if s.chofer:
                nombre_chofer = s.chofer.nombre
            elif s.vehiculo and s.vehiculo.chofer_custodio:
                nombre_chofer = s.vehiculo.chofer_custodio.nombre

            row = [
                semana_str,
                dia_nombre,
                f_salida,
                h_salida,
                f_retorno,
                s.usuario_solicitante.get_full_name() or s.usuario_solicitante.username,
                s.usuario_solicitante.unidad or "N/A",
                s.vehiculo.placa if s.vehiculo else "N/A",
                nombre_chofer,
                s.destino,
                s.motivo,
                s.km_salida if s.km_salida else "-",
                s.km_llegada if s.km_llegada else "-",
                s.estado
            ]
            ws.append(row)
            
            current_row = ws.max_row
            
            border_style = medium_border_top if nuevo_bloque_semana else thin_border
            
            for col_num in range(1, len(headers) + 1):
                cell = ws.cell(row=current_row, column=col_num)
                cell.border = border_style
                if col_num in [6, 7, 8, 9, 10, 11]:
                    cell.alignment = Alignment(horizontal="left", vertical="center")
                else:
                    cell.alignment = alignment_center

        ws.column_dimensions['A'].width = 12
        ws.column_dimensions['B'].width = 12
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 20
        ws.column_dimensions['F'].width = 25
        ws.column_dimensions['G'].width = 20
        ws.column_dimensions['H'].width = 12
        ws.column_dimensions['I'].width = 25
        ws.column_dimensions['J'].width = 30
        ws.column_dimensions['K'].width = 40
        ws.column_dimensions['L'].width = 10
        ws.column_dimensions['M'].width = 10
        ws.column_dimensions['N'].width = 15

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = f'attachment; filename={nombre_archivo}.xlsx'
        wb.save(response)
        return response


class ConductoresAdminView(LoginRequiredMixin, AdminAccessMixin, TemplateView):
    template_name = 'movilizacion/conductores_admin.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        context['usuarios_chofers'] = Usuario.objects.filter(rol='CHOFER').select_related('chofer_profile').order_by('username')
        context['conductores'] = Chofer.objects.select_related('usuario').prefetch_related('vehiculos_custodiados').all().order_by('nombre')
        
        # Con la relación directa, sabemos si el conductor está vinculado con un usuario
        context['conductores_sin_usuario'] = Chofer.objects.filter(usuario__isnull=True).count()
        
        return context
