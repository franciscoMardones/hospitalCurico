# core/management/commands/cargar_datos.py
from django.core.management.base import BaseCommand
from django.conf import settings
from pathlib import Path
import re
import pandas as pd
import unicodedata
from sqlalchemy import create_engine, text

class Command(BaseCommand):
    help = "Carga agenda e interconsultas a MySQL desde ./data con limpieza de columnas y textos."

    def handle(self, *args, **options):
        # --- Rutas y conexión ---
        base_dir = Path(settings.BASE_DIR)  # normalmente es la carpeta 'backend'
        data_dir = base_dir / "data"
        path_agenda = data_dir / "agenda_cirugia_infantil.csv"
        path_inter = data_dir / "interconsultas_cirugia_infantil.csv"

        if not path_agenda.exists():
            self.stderr.write(f"No existe: {path_agenda}")
            return
        if not path_inter.exists():
            self.stderr.write(f"No existe: {path_inter}")
            return

        db = settings.DATABASES["default"]
        user = db.get("USER")
        password = db.get("PASSWORD")
        host = db.get("HOST", "localhost")
        port = db.get("PORT", "3306")
        name = db.get("NAME")

        url = f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"
        engine = create_engine(url, pool_pre_ping=True)

        # --- Crea tablas si no existen ---
        DDL = """
        CREATE TABLE IF NOT EXISTS agenda_cirugia_infantil (
            establecimiento            VARCHAR(200) NULL,
            especialidad               VARCHAR(200) NULL,
            codigo_agenda              VARCHAR(100) NULL,
            nombre_agenda              VARCHAR(200) NULL,
            unidad_atencion            VARCHAR(200) NULL,
            modalidad_financiamiento   VARCHAR(200) NULL,
            rut_recurso                VARCHAR(20)  NULL,
            digito                     VARCHAR(5)   NULL,
            nombre_recurso             VARCHAR(200) NULL,
            tipo_recurso_profesion     VARCHAR(200) NULL,
            tipo_atencion              VARCHAR(200) NULL,
            fecha_atencion             DATE         NULL,
            hora_atencion              TIME         NULL,
            total_horas                INT          NULL,
            horas_utilizadas           INT          NULL,
            horas_disponibles          INT          NULL
        );

        CREATE TABLE IF NOT EXISTS interconsultas_cirugia_infantil (
            correlativo            BIGINT       NULL,
            fecha_citacion         DATETIME     NULL,
            rut                    VARCHAR(20)  NULL,
            nombre_paciente        VARCHAR(250) NULL,
            agenda                 VARCHAR(200) NULL,
            especialidad           VARCHAR(200) NULL,
            motivo_salida          VARCHAR(300) NULL,
            fecha_salida           DATE         NULL,
            usuario_saca           VARCHAR(200) NULL,
            establecimiento_saca   VARCHAR(250) NULL,
            observacion            TEXT         NULL,
            establecimiento_otorga VARCHAR(250) NULL,
            tipo_prestacion        VARCHAR(200) NULL,
            ref_interna            VARCHAR(150) NULL,
            fallecido              VARCHAR(5)   NULL,
            fecha_nacimiento       DATE         NULL,
            fecha_ingreso          DATE         NULL,
            diagnostico            TEXT         NULL,
            establecimiento_origen VARCHAR(250) NULL,
            direccion              VARCHAR(300) NULL,
            comuna                 VARCHAR(200) NULL,
            ref_priorizada         VARCHAR(50)  NULL,
            obs_priorizador        VARCHAR(300) NULL,
            estratificacion_g      VARCHAR(20)  NULL
        );
        """
        with engine.begin() as conn:
            for stmt in DDL.strip().split(";\n\n"):
                if stmt.strip():
                    conn.execute(text(stmt))

        # --- Helpers de limpieza ---
        def norm_cols(cols):
            out = []
            for col in cols:
                c = unicodedata.normalize("NFKD", str(col)).encode("ascii", "ignore").decode("utf-8")
                c = c.strip().lower()
                c = c.replace(" ", "_").replace("/", "_").replace(".", "")
                out.append(c)
            return out

        def limpiar_texto(s):
            if pd.isna(s):
                return None
            s = str(s).replace("\xa0", " ").replace("\u200b", " ").strip()
            s = re.sub(r"Ç[^:]*:\s*", "", s)  # elimina prefijos tipo "ÇXXXX: "
            s = re.sub(r"\s+", " ", s)
            return s or None

        def parse_fecha(s, with_time=False):
            s = limpiar_texto(s)
            if not s:
                return None
            try:
                if with_time:
                    return pd.to_datetime(s, dayfirst=True, errors="coerce").strftime("%Y-%m-%d %H:%M:%S")
                return pd.to_datetime(s, dayfirst=True, errors="coerce").strftime("%Y-%m-%d")
            except Exception:
                return None

        # --- Truncate antes de insertar (idempotente) ---
        with engine.begin() as conn:
            conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
            conn.execute(text("TRUNCATE TABLE agenda_cirugia_infantil"))
            conn.execute(text("TRUNCATE TABLE interconsultas_cirugia_infantil"))
            conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))

        # --- CARGA AGENDA ---
        self.stdout.write(">> Cargando agenda_cirugia_infantil...")
        agenda = pd.read_csv(path_agenda, sep=";", encoding="utf-8", dtype=str)
        agenda.columns = norm_cols(agenda.columns)
        self.stdout.write(f"Columnas detectadas: {agenda.columns.tolist()}")

        if "modalidad_de_financiamiento" in agenda.columns:
            agenda = agenda.rename(columns={"modalidad_de_financiamiento": "modalidad_financiamiento"})

        columns_expected_agenda = [
            "establecimiento", "especialidad", "codigo_agenda", "nombre_agenda",
            "unidad_atencion", "modalidad_financiamiento", "rut_recurso", "digito",
            "nombre_recurso", "tipo_recurso_profesion", "tipo_atencion",
            "fecha_atencion", "hora_atencion", "total_horas", "horas_utilizadas", "horas_disponibles"
        ]

        # Normaliza posibles variantes de 'tipo_recurso_profesion'
        for wrong in ["tipo_recurso_profesion", "tipo_recurso_profesion", "tipo_recurso_profesión"]:
            if wrong in agenda.columns:
                agenda = agenda.rename(columns={wrong: "tipo_recurso_profesion"})

        used_cols_agenda = [c for c in columns_expected_agenda if c in agenda.columns]
        agenda = agenda[used_cols_agenda]
        self.stdout.write(f"Columnas finales usadas: {used_cols_agenda}")

        for c in ["establecimiento", "especialidad", "codigo_agenda", "nombre_agenda", "unidad_atencion",
                  "modalidad_financiamiento", "rut_recurso", "digito", "nombre_recurso",
                  "tipo_recurso_profesion", "tipo_atencion", "hora_atencion"]:
            if c in agenda.columns:
                agenda[c] = agenda[c].map(limpiar_texto)

        if "fecha_atencion" in agenda.columns:
            agenda["fecha_atencion"] = agenda["fecha_atencion"].map(lambda x: parse_fecha(x, with_time=False))
        for c in ["total_horas", "horas_utilizadas", "horas_disponibles"]:
            if c in agenda.columns:
                agenda[c] = pd.to_numeric(agenda[c], errors="coerce").astype("Int64")

        agenda.to_sql("agenda_cirugia_infantil", engine, if_exists="append", index=False)
        self.stdout.write(self.style.SUCCESS(f" OK -> {len(agenda)} filas insertadas en agenda_cirugia_infantil"))

        # --- CARGA INTERCONSULTAS ---
        self.stdout.write("\n>> Cargando interconsultas_cirugia_infantil...")
        inter = pd.read_csv(path_inter, sep=";", encoding="utf-8", dtype=str)
        inter.columns = norm_cols(inter.columns)
        self.stdout.write(f"Columnas detectadas: {inter.columns.tolist()}")

        columns_expected_inter = [
            "correlativo", "fecha_citacion", "rut", "nombre_paciente", "agenda", "especialidad",
            "motivo_salida", "fecha_salida", "usuario_saca", "establecimiento_saca",
            "observacion", "establecimiento_otorga", "tipo_prestacion", "ref_interna",
            "fallecido", "fecha_nacimiento", "fecha_ingreso", "diagnostico",
            "establecimiento_origen", "direccion", "comuna", "ref_priorizada",
            "obs_priorizador", "estratificacion_g"
        ]

        used_cols_inter = [c for c in columns_expected_inter if c in inter.columns]
        inter = inter[used_cols_inter]
        self.stdout.write(f"Columnas finales usadas: {used_cols_inter}")

        for c in ["rut", "nombre_paciente", "agenda", "especialidad", "motivo_salida", "usuario_saca",
                  "establecimiento_saca", "observacion", "establecimiento_otorga", "tipo_prestacion",
                  "ref_interna", "fallecido", "diagnostico", "establecimiento_origen", "direccion",
                  "comuna", "ref_priorizada", "obs_priorizador", "estratificacion_g"]:
            if c in inter.columns:
                inter[c] = inter[c].map(limpiar_texto)

        if "fecha_citacion" in inter.columns:
            inter["fecha_citacion"] = inter["fecha_citacion"].map(lambda x: parse_fecha(x, with_time=True))
        for c in ["fecha_salida", "fecha_nacimiento", "fecha_ingreso"]:
            if c in inter.columns:
                inter[c] = inter[c].map(parse_fecha)

        if "correlativo" in inter.columns:
            inter["correlativo"] = pd.to_numeric(inter["correlativo"], errors="coerce").astype("Int64")

        inter.to_sql("interconsultas_cirugia_infantil", engine, if_exists="append", index=False)
        self.stdout.write(self.style.SUCCESS(f" OK -> {len(inter)} filas insertadas en interconsultas_cirugia_infantil"))

        self.stdout.write(self.style.SUCCESS("\n Carga completa con éxito."))
