from django.db import models

class Prediccion(models.Model):
    # ID de interconsulta en la base simulada (no FK directa)
    interconsulta_id = models.IntegerField()
    puntaje = models.FloatField()
    categoria = models.CharField(max_length=50)   # p.ej. 'alta', 'media', 'baja'
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ia_prediccion'

class LogEjecucion(models.Model):
    inicio = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    total_procesados = models.IntegerField(default=0)
    mensaje = models.TextField(blank=True, null=True)
    exito = models.BooleanField(default=True)

    class Meta:
        db_table = 'ia_log_ejecucion'

class MetricaModelo(models.Model):
    version = models.CharField(max_length=50)      # p.ej. 'rf_v1'
    precision = models.FloatField(null=True, blank=True)
    recall = models.FloatField(null=True, blank=True)
    f1 = models.FloatField(null=True, blank=True)
    auc = models.FloatField(null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ia_metrica_modelo'
