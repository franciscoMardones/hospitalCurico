# core/management/commands/export_ml_dataset.py
import csv
from pathlib import Path
from django.core.management.base import BaseCommand
from django.db import connection, connections
from django.conf import settings

HEADERS = [
    "correlativo", "rut", "nombre_paciente", "especialidad", "comuna",
    "fecha_ingreso", "fecha_citacion", "fecha_salida",
    "diagnostico", "motivo_salida", "fallecido",
    "edad", "dias_espera", "dia_semana", "hora_citacion",
    "k_fimosis", "k_criptorquidia", "k_hernia", "k_hidrocele",
    "prioridad_score"
]

SQL_FROM_TABLE_DEFAULT = """
SELECT
    correlativo,
    rut,
    nombre_paciente,
    especialidad,
    comuna,
    DATE_FORMAT(fecha_ingreso, '%Y-%m-%d') AS fecha_ingreso,
    DATE_FORMAT(fecha_citacion, '%Y-%m-%d %H:%i:%s') AS fecha_citacion,
    DATE_FORMAT(fecha_salida, '%Y-%m-%d') AS fecha_salida,
    diagnostico,
    motivo_salida,
    fallecido,
    edad,
    dias_espera,
    dia_semana,
    hora_citacion,
    k_fimosis,
    k_criptorquidia,
    k_hernia,
    k_hidrocele,
    prioridad_score
FROM features_interconsultas
ORDER BY prioridad_score DESC, dias_espera DESC;
"""

SQL_FROM_VIEW_SIMULADA = """
SELECT
    correlativo,
    rut,
    nombre_paciente,
    especialidad,
    comuna,
    DATE_FORMAT(fecha_ingreso, '%Y-%m-%d') AS fecha_ingreso,
    DATE_FORMAT(fecha_citacion, '%Y-%m-%d %H:%i:%s') AS fecha_citacion,
    DATE_FORMAT(fecha_salida, '%Y-%m-%d') AS fecha_salida,
    diagnostico,
    motivo_salida,
    fallecido,
    edad,
    dias_espera,
    dia_semana,
    hora_citacion,
    k_fimosis,
    k_criptorquidia,
    k_hernia,
    k_hidrocele,
    prioridad_score
FROM interconsultas_features_v
ORDER BY prioridad_score DESC, dias_espera DESC;
"""

class Command(BaseCommand):
    help = "Exporta dataset para ML a CSV. Prioriza tabla persistente en default; si no existe, usa la vista en simulada."

    def handle(self, *args, **options):
        base_dir = Path(settings.BASE_DIR)
        export_dir = base_dir / "exports"
        export_dir.mkdir(exist_ok=True)
        out_csv = export_dir / "ml_dataset.csv"

        self.stdout.write(f">> Exportando a {out_csv}")

        rows = []
        columns = HEADERS

        # 1) Intentar desde default.features_interconsultas
        try:
            with connection.cursor() as cur:
                cur.execute(SQL_FROM_TABLE_DEFAULT)
                rows = cur.fetchall()
                columns = [col[0] for col in cur.description]
                self.stdout.write(">> Usando default.features_interconsultas")
        except Exception:
            # 2) Fallback: simulada.interconsultas_features_v
            self.stdout.write(">> Tabla no disponible. Usando simulada.interconsultas_features_v")
            with connections['simulada'].cursor() as cur:
                cur.execute(SQL_FROM_VIEW_SIMULADA)
                rows = cur.fetchall()
                columns = [col[0] for col in cur.description]

        dict_rows = []
        for row in rows:
            d = dict(zip(columns, row))
            for k, v in d.items():
                d[k] = "" if v is None else str(v)
            dict_rows.append(d)

        with out_csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=HEADERS)
            writer.writeheader()
            for d in dict_rows:
                writer.writerow({k: d.get(k, "") for k in HEADERS})

        self.stdout.write(self.style.SUCCESS(f"✅ Exportación completa: {out_csv}"))
