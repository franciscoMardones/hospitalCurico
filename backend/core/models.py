# core/models.py
from django.db import models


# ------------ Tablas base ------------
class AgendaCirugiaInfantil(models.Model):
    id = models.AutoField(primary_key=True)
    establecimiento = models.CharField(max_length=200, null=True, blank=True)
    especialidad = models.CharField(max_length=200, null=True, blank=True)
    codigo_agenda = models.CharField(max_length=100, null=True, blank=True)
    nombre_agenda = models.CharField(max_length=200, null=True, blank=True)
    unidad_atencion = models.CharField(max_length=200, null=True, blank=True)
    modalidad_financiamiento = models.CharField(max_length=200, null=True, blank=True)
    rut_recurso = models.CharField(max_length=20, null=True, blank=True)
    digito = models.CharField(max_length=5, null=True, blank=True)
    nombre_recurso = models.CharField(max_length=200, null=True, blank=True)
    tipo_recurso_profesion = models.CharField(max_length=200, null=True, blank=True)
    tipo_atencion = models.CharField(max_length=200, null=True, blank=True)
    fecha_atencion = models.DateField(null=True, blank=True)
    hora_atencion = models.TimeField(null=True, blank=True)
    total_horas = models.IntegerField(null=True, blank=True)
    horas_utilizadas = models.IntegerField(null=True, blank=True)
    horas_disponibles = models.IntegerField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "agenda_cirugia_infantil"


class InterconsultaCirugiaInfantil(models.Model):
    id = models.AutoField(primary_key=True)
    correlativo = models.BigIntegerField(null=True, blank=True)
    fecha_citacion = models.DateTimeField(null=True, blank=True)
    rut = models.CharField(max_length=20, null=True, blank=True)
    nombre_paciente = models.CharField(max_length=250, null=True, blank=True)
    agenda = models.CharField(max_length=200, null=True, blank=True)
    especialidad = models.CharField(max_length=200, null=True, blank=True)
    motivo_salida = models.CharField(max_length=300, null=True, blank=True)
    fecha_salida = models.DateField(null=True, blank=True)
    observacion = models.TextField(null=True, blank=True)
    tipo_prestacion = models.CharField(max_length=200, null=True, blank=True)
    ref_interna = models.CharField(max_length=150, null=True, blank=True)
    fallecido = models.CharField(max_length=5, null=True, blank=True)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    fecha_ingreso = models.DateField(null=True, blank=True)
    diagnostico = models.TextField(null=True, blank=True)
    establecimiento_origen = models.CharField(max_length=250, null=True, blank=True)
    direccion = models.CharField(max_length=300, null=True, blank=True)
    comuna = models.CharField(max_length=200, null=True, blank=True)
    ref_priorizada = models.CharField(max_length=50, null=True, blank=True)
    obs_priorizador = models.CharField(max_length=300, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "interconsultas_cirugia_infantil"


# ------------ Vistas ------------
class AgendaDisponibilidadV(models.Model):
    especialidad = models.CharField(max_length=200, null=True)
    fecha_atencion = models.DateField(null=True)
    horas_disponibles_dia = models.IntegerField(null=True)
    primera_hora_disponible = models.TimeField(null=True)

    class Meta:
        managed = False
        db_table = "agenda_disponibilidad_v"


class AgendaProximaDisponibilidadV(models.Model):
    especialidad = models.CharField(max_length=200, null=True)
    proxima_fecha_disponible = models.DateField(null=True)

    class Meta:
        managed = False
        db_table = "agenda_proxima_disponibilidad_v"


class InterconsultasFeaturesV(models.Model):
    correlativo = models.BigIntegerField(primary_key=True)
    rut = models.CharField(max_length=20, null=True)
    nombre_paciente = models.CharField(max_length=250, null=True)
    especialidad = models.CharField(max_length=200, null=True)
    comuna = models.CharField(max_length=200, null=True)
    fecha_ingreso = models.DateField(null=True)
    fecha_citacion = models.DateTimeField(null=True)
    fecha_salida = models.DateField(null=True)
    diagnostico = models.TextField(null=True)
    motivo_salida = models.CharField(max_length=300, null=True)
    fallecido = models.CharField(max_length=5, null=True)

    edad = models.IntegerField(null=True)
    dias_espera = models.IntegerField(null=True)
    dia_semana = models.IntegerField(null=True)
    hora_citacion = models.IntegerField(null=True)

    k_fimosis = models.IntegerField(null=True)
    k_criptorquidia = models.IntegerField(null=True)
    k_hernia = models.IntegerField(null=True)
    k_hidrocele = models.IntegerField(null=True)

    prioridad_score = models.IntegerField(null=True)

    class Meta:
        managed = False
        db_table = "interconsultas_features_v"

class ReservaAgenda(models.Model):
    id = models.AutoField(primary_key=True)
    correlativo = models.BigIntegerField()
    rut_paciente = models.CharField(max_length=20, null=True)
    nombre_paciente = models.CharField(max_length=250, null=True)
    especialidad = models.CharField(max_length=200, null=True)
    agenda = models.CharField(max_length=200, null=True)
    establecimiento = models.CharField(max_length=200, null=True)
    fecha = models.DateField()
    hora = models.TimeField(null=True)
    rut_recurso = models.CharField(max_length=20, null=True)
    nombre_recurso = models.CharField(max_length=200, null=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "reservas_agenda"

    def __str__(self):
        return f"Reserva {self.correlativo} {self.fecha} {self.hora}"

