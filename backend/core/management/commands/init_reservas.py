# core/management/commands/init_reservas.py
from django.core.management.base import BaseCommand
from django.db import connection

DDL = """
CREATE TABLE IF NOT EXISTS reservas_agenda (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  correlativo BIGINT NOT NULL,
  rut_paciente VARCHAR(20) NULL,
  nombre_paciente VARCHAR(250) NULL,
  especialidad VARCHAR(200) NULL,
  agenda VARCHAR(200) NULL,
  establecimiento VARCHAR(200) NULL,
  fecha DATE NOT NULL,
  hora TIME NULL,
  rut_recurso VARCHAR(20) NULL,
  nombre_recurso VARCHAR(200) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_reserva (correlativo, fecha, hora, rut_recurso)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

INDEXES = [
    "CREATE INDEX idx_res_correlativo ON reservas_agenda (correlativo);",
    "CREATE INDEX idx_res_fecha ON reservas_agenda (fecha);",
    "CREATE INDEX idx_res_recurso ON reservas_agenda (rut_recurso);",
]

class Command(BaseCommand):
    help = "Crea la tabla reservas_agenda en la DB 'default' si no existe"

    def handle(self, *args, **options):
        with connection.cursor() as cur:
            self.stdout.write(">> Creando tabla reservas_agenda si no existe ...")
            cur.execute(DDL)
            for sql in INDEXES:
                try:
                    cur.execute(sql)
                except Exception:
                    pass
        self.stdout.write(self.style.SUCCESS("✅ Tabla reservas_agenda OK"))
