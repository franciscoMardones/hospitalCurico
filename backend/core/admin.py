# core/admin.py
from django.contrib import admin
from django.http import HttpResponse
import csv
from .models import (
    AgendaCirugiaInfantil,
    InterconsultaCirugiaInfantil,
    InterconsultasFeaturesV,
    AgendaDisponibilidadV,
    AgendaProximaDisponibilidadV,
    ReservaAgenda,
)

@admin.register(ReservaAgenda)
class ReservaAgendaAdmin(admin.ModelAdmin):
    list_display = ("id","correlativo","fecha","hora","rut_recurso","nombre_recurso","especialidad","establecimiento","agenda","created_at")
    search_fields = ("correlativo","rut_recurso","nombre_recurso","especialidad","agenda","establecimiento")
    list_filter = ("especialidad","fecha")


# --------- Utilidades ---------
def export_as_csv_action(description="Exportar a CSV"):
    """
    Crea una acción de admin para exportar el queryset mostrado/seleccionado a CSV.
    """
    def export_as_csv(modeladmin, request, queryset):
        meta = modeladmin.model._meta
        field_names = [f.name for f in meta.fields]

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename={meta.model_name}.csv'
        writer = csv.writer(response)

        writer.writerow(field_names)
        for obj in queryset:
            row = []
            for field in field_names:
                val = getattr(obj, field, "")
                # limpiar NBSP en rut u otros textos
                if isinstance(val, str):
                    val = val.replace("\xa0", " ").strip()
                row.append(val)
            writer.writerow(row)
        return response
    export_as_csv.short_description = description
    return export_as_csv


class ReadOnlyAdmin(admin.ModelAdmin):
    """Base para vistas de solo lectura en Admin."""
    actions = [export_as_csv_action("Exportar a CSV (seleccionados)")]
    list_per_page = 50

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# --------- Admin: Interconsultas base (lista de espera) ---------
@admin.register(InterconsultaCirugiaInfantil)
class InterconsultaCirugiaInfantilAdmin(ReadOnlyAdmin):
    list_display = (
        "correlativo", "rut", "nombre_paciente", "especialidad", "comuna",
        "fecha_ingreso", "fecha_citacion", "fecha_salida", "tipo_prestacion",
        "motivo_salida", "fallecido",
    )
    search_fields = ("rut", "nombre_paciente", "diagnostico", "comuna", "especialidad", "agenda")
    list_filter = ("especialidad", "comuna", "motivo_salida", "fallecido", "tipo_prestacion")
    date_hierarchy = "fecha_ingreso"


# --------- Admin: Features para IA ---------
@admin.register(InterconsultasFeaturesV)
class InterconsultasFeaturesVAdmin(ReadOnlyAdmin):
    list_display = (
        "correlativo", "rut", "nombre_paciente", "edad", "dias_espera",
        "prioridad_score", "k_fimosis", "k_criptorquidia", "k_hernia", "k_hidrocele",
        "especialidad", "comuna",
    )
    search_fields = ("rut", "nombre_paciente", "diagnostico", "comuna", "especialidad")
    list_filter = ("prioridad_score", "comuna", "especialidad")
    ordering = ("-prioridad_score", "-dias_espera")


# --------- Admin: Agenda (slots) ---------
@admin.register(AgendaCirugiaInfantil)
class AgendaCirugiaInfantilAdmin(ReadOnlyAdmin):
    list_display = (
        "fecha_atencion", "hora_atencion", "especialidad", "nombre_agenda",
        "nombre_recurso", "horas_disponibles", "horas_utilizadas", "establecimiento",
    )
    search_fields = ("nombre_recurso", "nombre_agenda", "especialidad", "establecimiento", "rut_recurso")
    list_filter = ("especialidad", "establecimiento", "nombre_agenda")
    date_hierarchy = "fecha_atencion"
    ordering = ("fecha_atencion", "hora_atencion")


# --------- Admin: Vistas de disponibilidad ---------
@admin.register(AgendaDisponibilidadV)
class AgendaDisponibilidadVAdmin(ReadOnlyAdmin):
    list_display = ("especialidad", "fecha_atencion", "horas_disponibles_dia", "primera_hora_disponible")
    list_filter = ("especialidad",)
    date_hierarchy = "fecha_atencion"
    ordering = ("fecha_atencion",)


@admin.register(AgendaProximaDisponibilidadV)
class AgendaProximaDisponibilidadVAdmin(ReadOnlyAdmin):
    list_display = ("especialidad", "proxima_fecha_disponible")
    list_filter = ("especialidad",)
    ordering = ("proxima_fecha_disponible",)
