# -*- coding: utf-8 -*-
import re
import pandas as pd
import unicodedata
from sqlalchemy import create_engine, text, inspect
from datetime import datetime

# ---------- CONFIGURACIÓN ----------
USER = "root"
PASSWORD = "Acf.191201"
HOST = "localhost"
DB = "hospital_curico"

BASE_DIR = r"C:\Users\Francisco Mardones\hospital_curico\backend"
PATH_AGENDA = BASE_DIR + r"\data\agenda_cirugia_infantil.csv"
PATH_INTER = BASE_DIR + r"\data\interconsultas_cirugia_infantil.csv"
LOG_PATH = BASE_DIR + r"\cargar_datos_log.txt"

# ---------- CONEXIÓN ----------
engine = create_engine(
    f"mysql+pymysql://{USER}:{PASSWORD}@{HOST}/{DB}?charset=utf8mb4",
    pool_pre_ping=True
)

# ---------- FUNCIONES AUXILIARES ----------
def log(msg):
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}\n")
    print(msg)

def limpiar_texto(s):
    if pd.isna(s):
        return None
    s = str(s).replace("\xa0", " ").replace("\u200b", " ").strip()
    s = re.sub(r"\s+", " ", s)
    return s if s else None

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

def limpiar_columnas(df):
    df.columns = [
        unicodedata.normalize('NFKD', col)
        .encode('ascii', 'ignore')
        .decode('utf-8')
        .lower()
        .strip()
        .replace(" ", "_")
        .replace("__", "_")
        for col in df.columns
    ]
    return df

def normalizar_columnas(df, tabla, engine):
    inspector = inspect(engine)
    cols_mysql = [c["name"] for c in inspector.get_columns(tabla)]
    reemplazos = {
        "modalidad_de_financiamiento": "modalidad_financiamiento",
        "tipo_recurso/profesion": "tipo_recurso_profesion"
    }
    df.rename(columns=reemplazos, inplace=True)
    df = df[[c for c in df.columns if c in cols_mysql]]
    return df

def validar_datos(df, tabla):
    errores = []
    if tabla == "agenda_cirugia_infantil":
        if "fecha_atencion" in df.columns:
            errores.extend(df[df["fecha_atencion"].isna()].index.tolist())
    elif tabla == "interconsultas_cirugia_infantil":
        if "rut" in df.columns:
            errores.extend(df[df["rut"].isna()].index.tolist())

    if errores:
        log(f" {len(errores)} filas omitidas por datos inválidos en {tabla}")
        df = df.drop(errores)
    return df

def limpiar_tabla(tabla):
    with engine.begin() as conn:
        conn.execute(text(f"DELETE FROM {tabla}"))
    log(f" Tabla {tabla} limpiada antes de nueva carga.")

# ---------- CARGA ----------
def cargar_tabla(path, tabla, limpiar=False, with_time=False):
    log(f"\n===== CARGANDO TABLA: {tabla} =====")
    df = pd.read_csv(path, sep=";", encoding="utf-8", dtype=str)
    df = limpiar_columnas(df)
    df = normalizar_columnas(df, tabla, engine)

    if limpiar:
        limpiar_tabla(tabla)

    # Validaciones y limpiezas
    df = validar_datos(df, tabla)
    for c in df.select_dtypes(include=["object"]).columns:
        df[c] = df[c].map(limpiar_texto)

    # Conversión de fechas
    if "fecha_citacion" in df.columns:
        df["fecha_citacion"] = df["fecha_citacion"].map(lambda x: parse_fecha(x, with_time=True))
    for c in ["fecha_atencion", "fecha_salida", "fecha_nacimiento", "fecha_ingreso"]:
        if c in df.columns:
            df[c] = df[c].map(lambda x: parse_fecha(x, with_time=False))

    df.to_sql(tabla, engine, if_exists="append", index=False)
    log(f" {len(df)} filas insertadas en {tabla}")

# ---------- EJECUCIÓN ----------
open(LOG_PATH, "w").close()  # limpia log
log("Inicio de carga completa")

cargar_tabla(PATH_AGENDA, "agenda_cirugia_infantil", limpiar=True)
cargar_tabla(PATH_INTER, "interconsultas_cirugia_infantil", limpiar=True, with_time=True)

log("\n Carga finalizada correctamente.")
print(f"\n Revisa el log en: {LOG_PATH}")
