# core/management/commands/refresh_features.py
from django.core.management.base import BaseCommand
from django.db import connection, connections, transaction

DDL = """
CREATE TABLE IF NOT EXISTS features_interconsultas (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  correlativo BIGINT UNIQUE,
  fecha_calculo DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

  rut VARCHAR(20),
  nombre_paciente VARCHAR(250),
  especialidad VARCHAR(200),
  comuna VARCHAR(200),

  fecha_ingreso DATE,
  fecha_citacion DATETIME,
  fecha_salida DATE,

  diagnostico TEXT,
  motivo_salida VARCHAR(300),
  fallecido VARCHAR(5),

  edad INT,
  dias_espera INT,
  dia_semana TINYINT,
  hora_citacion TINYINT,

  k_fimosis TINYINT,
  k_criptorquidia TINYINT,
  k_hernia TINYINT,
  k_hidrocele TINYINT,

  prioridad_score TINYINT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

# sin IF NOT EXISTS (MySQL puede no soportarlo para índices). Usamos try/except.
CREATE_INDEXES = [
    "CREATE INDEX idx_feat_corr ON features_interconsultas (correlativo);",
    "CREATE INDEX idx_feat_prio ON features_interconsultas (prioridad_score);",
    "CREATE INDEX idx_feat_dias ON features_interconsultas (dias_espera);",
    "CREATE INDEX idx_feat_espec ON features_interconsultas (especialidad);",
]

SELECT_FROM_SIMULADA = """
SELECT
    correlativo,
    rut, nombre_paciente, especialidad, comuna,
    fecha_ingreso, fecha_citacion, fecha_salida,
    diagnostico, motivo_salida, fallecido,
    edad, dias_espera, dia_semana, hora_citacion,
    k_fimosis, k_criptorquidia, k_hernia, k_hidrocele,
    prioridad_score
FROM interconsultas_features_v
ORDER BY prioridad_score DESC, dias_espera DESC, correlativo DESC
"""

INSERT_DEFAULT = """
INSERT INTO features_interconsultas (
    correlativo, fecha_calculo,
    rut, nombre_paciente, especialidad, comuna,
    fecha_ingreso, fecha_citacion, fecha_salida,
    diagnostico, motivo_salida, fallecido,
    edad, dias_espera, dia_semana, hora_citacion,
    k_fimosis, k_criptorquidia, k_hernia, k_hidrocele,
    prioridad_score
) VALUES (
    %s, NOW(),
    %s, %s, %s, %s,
    %s, %s, %s,
    %s, %s, %s,
    %s, %s, %s, %s,
    %s, %s, %s, %s,
    %s
)
"""

BATCH_SIZE = 1000


class Command(BaseCommand):
    help = "Refresca features_interconsultas en la DB default (hospital_ia) leyendo desde la DB simulada (hospital_curico)."

    def handle(self, *args, **options):
        self.stdout.write(">> Creando tabla features_interconsultas si no existe (default)...")
        with connection.cursor() as cur:
            cur.execute(DDL)
            for sql in CREATE_INDEXES:
                try:
                    cur.execute(sql)
                except Exception:
                    # índice ya existe -> ignorar
                    pass

        self.stdout.write(">> Cargando dataset desde simulada.interconsultas_features_v ...")
        # nos conectamos a la DB simulada para leer la vista
        sim_cur = connections['simulada'].cursor()
        try:
            sim_cur.execute(SELECT_FROM_SIMULADA)
            rows = sim_cur.fetchall()
        except Exception as e:
            self.stderr.write(self.style.ERROR(
                f"ERROR: No pude leer desde simulada.interconsultas_features_v: {e}"
            ))
            return
        finally:
            sim_cur.close()

        self.stdout.write(f">> {len(rows)} filas obtenidas. Limpiando tabla destino (default.features_interconsultas) ...")
        with connection.cursor() as cur, transaction.atomic():
            cur.execute("TRUNCATE TABLE features_interconsultas")

        self.stdout.write(">> Insertando en lotes...")
        with connection.cursor() as cur, transaction.atomic():
            batch = []
            inserted = 0
            for r in rows:
                # r = tuple siguiendo el SELECT; mapeamos al INSERT:
                # (corr, rut, nombre, espec, comuna, f_ing, f_cit, f_sal, diag, motivo, fall, edad, dias, dia_sem, hora_cit, k_fim, k_crit, k_hern, k_hidr, prio)
                batch.append((
                    r[0],   # correlativo
                    r[1], r[2], r[3], r[4],
                    r[5], r[6], r[7],
                    r[8], r[9], r[10],
                    r[11], r[12], r[13], r[14],
                    r[15], r[16], r[17], r[18],
                    r[19]
                ))

                if len(batch) >= BATCH_SIZE:
                    cur.executemany(INSERT_DEFAULT, batch)
                    inserted += len(batch)
                    batch = []

            if batch:
                cur.executemany(INSERT_DEFAULT, batch)
                inserted += len(batch)

        self.stdout.write(self.style.SUCCESS(f"✅ Inserción completa. {inserted} filas en features_interconsultas (default)."))
