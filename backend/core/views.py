# core/views.py
from __future__ import annotations

import json
from datetime import date

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_time

from django.db import connection, connections, transaction

from .decorators import api_key_required

from .models import (
    InterconsultasFeaturesV,
    AgendaDisponibilidadV,
    AgendaCirugiaInfantil,
    InterconsultaCirugiaInfantil,
)

# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def _paginate(request, queryset_or_list, default=50):
    """
    Admite QuerySet (values()/values_list()) o listas de dicts.
    """
    page = int(request.GET.get("page", 1))
    page_size = int(request.GET.get("page_size", default))
    paginator = Paginator(queryset_or_list, page_size)
    page_obj = paginator.get_page(page)
    return {
        "count": paginator.count,
        "num_pages": paginator.num_pages,
        "page": page_obj.number,
        "results": list(page_obj.object_list),
    }

# -----------------------------------------------------------------------------
# Raíz: índice simple de endpoints
# -----------------------------------------------------------------------------
@require_GET
def api_root(request):
    return JsonResponse({
        "name": "Hospital IA API",
        "version": "v1",
        "endpoints": {
            "features": "/api/interconsultas/features?especialidad=PEDIATRICA&min_dias_espera=30&page_size=20",
            "disponibilidad": "/api/agenda/disponibilidad?especialidad=PEDIATRICA&desde=2025-08-01&hasta=2025-12-31",
            "proxima": "/api/agenda/proxima?especialidad=PEDIATRICA",
            "sugerencias": "/api/interconsultas/sugerencias?correlativo=<id>",
            "agendar (POST)": "/api/interconsultas/agendar",
            "reservas (GET)": "/api/interconsultas/reservas?correlativo=<id>",
        }
    })

# -----------------------------------------------------------------------------
# 1) Features IA
# -----------------------------------------------------------------------------
@require_GET
@api_key_required
def api_interconsultas_features(request):
    qs = InterconsultasFeaturesV.objects.all()

    # Filtros
    comuna = request.GET.get("comuna")
    espec = request.GET.get("especialidad")
    min_dias = request.GET.get("min_dias_espera")
    max_dias = request.GET.get("max_dias_espera")
    buscar = request.GET.get("buscar")  # nombre paciente

    if comuna:
        qs = qs.filter(comuna__icontains=comuna)
    if espec:
        qs = qs.filter(especialidad__icontains=espec)
    if min_dias:
        try:
            qs = qs.filter(dias_espera__gte=int(min_dias))
        except ValueError:
            pass
    if max_dias:
        try:
            qs = qs.filter(dias_espera__lte=int(max_dias))
        except ValueError:
            pass
    if buscar:
        qs = qs.filter(nombre_paciente__icontains=buscar)

    qs = qs.order_by("-prioridad_score", "-dias_espera")

    data = list(qs.values(
        "correlativo", "rut", "nombre_paciente", "edad", "dias_espera",
        "especialidad", "comuna", "prioridad_score",
        "k_fimosis", "k_criptorquidia", "k_hernia", "k_hidrocele"
    ))

    # Limpieza RUT
    for r in data:
        r["rut"] = (r.get("rut") or "").replace("\xa0", "").strip()

    return JsonResponse(_paginate(request, data))

# -----------------------------------------------------------------------------
# 2) Disponibilidad agregada por día (vista)
#    >>> AQUÍ VA LA VALIDACIÓN DE FECHAS <<<
# -----------------------------------------------------------------------------
@require_GET
@api_key_required
def api_agenda_disponibilidad(request):
    """
    Disponibilidad agregada por día (SQL VIEW simulada.agenda_disponibilidad_v).
    Filtros: especialidad (icontains), desde, hasta (YYYY-MM-DD).
    """
    qs = AgendaDisponibilidadV.objects.all()

    espec = request.GET.get("especialidad")
    desde_str = request.GET.get("desde")
    hasta_str = request.GET.get("hasta")

    if espec:
        qs = qs.filter(especialidad__icontains=espec)

    # Validación fechas
    if desde_str:
        d = parse_date(desde_str)
        if not d:
            return JsonResponse({"error": "Parámetro 'desde' inválido. Formato esperado YYYY-MM-DD."}, status=400)
        qs = qs.filter(fecha_atencion__gte=d)

    if hasta_str:
        h = parse_date(hasta_str)
        if not h:
            return JsonResponse({"error": "Parámetro 'hasta' inválido. Formato esperado YYYY-MM-DD."}, status=400)
        qs = qs.filter(fecha_atencion__lte=h)

    qs = qs.order_by("fecha_atencion")

    data = qs.values(
        "especialidad", "fecha_atencion",
        "horas_disponibles_dia", "primera_hora_disponible"
    )
    return JsonResponse(_paginate(request, data))

# -----------------------------------------------------------------------------
# 3) Próxima disponibilidad con slots reales (tablas base simulada)
# -----------------------------------------------------------------------------
@require_GET
@api_key_required
def api_agenda_proxima(request):
    espec = (request.GET.get("especialidad") or "").strip()
    if not espec:
        return JsonResponse({"error": "Falta parámetro 'especialidad'."}, status=400)

    today = date.today()

    qs = AgendaCirugiaInfantil.objects.filter(
        especialidad__icontains=espec,
        fecha_atencion__gte=today,
        horas_disponibles__gt=0
    ).order_by("fecha_atencion", "hora_atencion")

    row = qs.values(
        "especialidad", "nombre_agenda", "fecha_atencion", "hora_atencion",
        "nombre_recurso", "rut_recurso", "horas_disponibles", "establecimiento"
    ).first()

    if not row:
        return JsonResponse({"count": 0, "results": []})

    return JsonResponse({
        "count": 1,
        "results": [{
            "especialidad": row["especialidad"],
            "agenda": row["nombre_agenda"],
            "fecha_atencion": str(row["fecha_atencion"]),
            "hora_atencion": str(row["hora_atencion"]) if row["hora_atencion"] else None,
            "profesional": row["nombre_recurso"],
            "rut_profesional": row["rut_recurso"],
            "establecimiento": row["establecimiento"],
            "horas_disponibles_slot": row["horas_disponibles"],
        }]
    })

# -----------------------------------------------------------------------------
# 4) Métricas simples (desde features)
# -----------------------------------------------------------------------------
@require_GET
@api_key_required
def api_metrics_resumen(request):
    total_features = InterconsultasFeaturesV.objects.count()
    total_en_espera = InterconsultasFeaturesV.objects.filter(fecha_citacion__isnull=True).count()

    dias = list(
        InterconsultasFeaturesV.objects.filter(dias_espera__isnull=False)
        .values_list("dias_espera", flat=True)
    )
    prom_dias = round(sum(dias) / len(dias), 1) if dias else 0.0

    return JsonResponse({
        "total_registros": total_features,
        "en_espera": total_en_espera,
        "promedio_dias_espera": prom_dias,
    })

# -----------------------------------------------------------------------------
# 5) Sugerencias de agenda para un correlativo (desde tablas base)
# -----------------------------------------------------------------------------
@require_GET
@api_key_required
def api_interconsultas_sugerencias(request):
    corr = request.GET.get("correlativo")
    if not corr:
        return JsonResponse({"error": "Falta parámetro 'correlativo'."}, status=400)

    try:
        inter = InterconsultaCirugiaInfantil.objects.get(correlativo=corr)
    except InterconsultaCirugiaInfantil.DoesNotExist:
        return JsonResponse({"error": "Correlativo no encontrado."}, status=404)

    especialidad = (inter.especialidad or "").strip()
    today = date.today()

    qs = AgendaCirugiaInfantil.objects.filter(
        fecha_atencion__gte=today,
        horas_disponibles__gt=0
    )
    if especialidad:
        qs = qs.filter(especialidad__icontains=especialidad)

    qs = qs.order_by("fecha_atencion", "hora_atencion")

    sugerencias = list(qs.values(
        "fecha_atencion", "hora_atencion", "nombre_recurso", "rut_recurso",
        "nombre_agenda", "establecimiento", "horas_disponibles"
    )[:5])

    return JsonResponse({
        "paciente": {
            "correlativo": inter.correlativo,
            "rut": inter.rut.strip() if inter.rut else None,
            "nombre_paciente": inter.nombre_paciente,
            "especialidad": inter.especialidad,
            "comuna": inter.comuna,
            "diagnostico": inter.diagnostico,
        },
        "sugerencias": [{
            "fecha": str(s["fecha_atencion"]),
            "hora": str(s["hora_atencion"]) if s["hora_atencion"] else None,
            "profesional": s["nombre_recurso"],
            "rut_profesional": s["rut_recurso"],
            "agenda": s["nombre_agenda"],
            "establecimiento": s["establecimiento"],
            "horas_disponibles_slot": s["horas_disponibles"],
        } for s in sugerencias]
    })

# -----------------------------------------------------------------------------
# 6) Agendar (POST): consume 1 cupo y registra en reservas_agenda
# -----------------------------------------------------------------------------
@csrf_exempt
@require_POST
@api_key_required
def api_interconsultas_agendar(request):
    """
    Body JSON:
    {
      "correlativo": 4602443,
      "fecha": "2025-08-25",
      "hora": "17:00",
      "rut_recurso": "14344896"
    }
    """
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"error": "JSON inválido"}, status=400)

    correlativo = payload.get("correlativo")
    fecha_str = payload.get("fecha")
    hora_str = payload.get("hora")
    rut_recurso = payload.get("rut_recurso")

    if not all([correlativo, fecha_str, hora_str, rut_recurso]):
        return JsonResponse({"error": "Faltan campos: correlativo, fecha, hora, rut_recurso"}, status=400)

    fecha = parse_date(fecha_str)
    if not fecha:
        return JsonResponse({"error": "fecha inválida (YYYY-MM-DD)"}, status=400)
    hora = parse_time(hora_str)
    if not hora:
        return JsonResponse({"error": "hora inválida (HH:MM)"}, status=400)

    # 1) Validar correlativo en FEATURES (default)
    with connection.cursor() as cur:
        cur.execute("""
            SELECT correlativo, rut, nombre_paciente, especialidad, comuna
            FROM features_interconsultas
            WHERE correlativo = %s
        """, [correlativo])
        row = cur.fetchone()

    if not row:
        return JsonResponse({"error": "Correlativo no encontrado en features_interconsultas"}, status=404)

    corr, rut_pac, nom_pac, espec, comuna = row

    # 2) Consumir cupo en simulada.agenda_cirugia_infantil
    sim_cur = connections["simulada"].cursor()
    try:
        sim_cur.execute("""
            SELECT establecimiento, nombre_agenda, nombre_recurso
            FROM agenda_cirugia_infantil
            WHERE fecha_atencion = %s
              AND hora_atencion = %s
              AND rut_recurso = %s
              AND IFNULL(horas_disponibles,0) > 0
            LIMIT 1
        """, [fecha, hora, rut_recurso])
        slot = sim_cur.fetchone()
        if not slot:
            return JsonResponse({"error": "No hay disponibilidad para ese recurso en esa fecha/hora"}, status=409)

        establecimiento, nombre_agenda, nombre_recurso = slot

        sim_cur.execute("""
            UPDATE agenda_cirugia_infantil
               SET horas_disponibles = horas_disponibles - 1
             WHERE fecha_atencion = %s
               AND hora_atencion = %s
               AND rut_recurso = %s
               AND IFNULL(horas_disponibles,0) > 0
             LIMIT 1
        """, [fecha, hora, rut_recurso])
        if sim_cur.rowcount != 1:
            return JsonResponse({"error": "Ocupado por concurrencia, intente otra vez"}, status=409)
    except Exception as e:
        return JsonResponse({"error": f"Error simulada.update: {e}"}, status=500)
    finally:
        sim_cur.close()

    # 3) Insertar en default.reservas_agenda; si falla, compensar (+1)
    try:
        with connection.cursor() as cur, transaction.atomic():
            cur.execute("""
                INSERT INTO reservas_agenda
                (correlativo, rut_paciente, nombre_paciente, especialidad, agenda, establecimiento,
                 fecha, hora, rut_recurso, nombre_recurso, created_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
            """, [
                corr, rut_pac, nom_pac, espec, nombre_agenda, establecimiento,
                fecha, hora, rut_recurso, nombre_recurso
            ])
    except Exception as e:
        # compensación
        sim_cur = connections["simulada"].cursor()
        try:
            sim_cur.execute("""
                UPDATE agenda_cirugia_infantil
                   SET horas_disponibles = horas_disponibles + 1
                 WHERE fecha_atencion = %s
                   AND hora_atencion = %s
                   AND rut_recurso = %s
                 LIMIT 1
            """, [fecha, hora, rut_recurso])
        finally:
            sim_cur.close()
        return JsonResponse({"error": f"Error al registrar reserva, se revirtió cupo: {e}"}, status=500)

    return JsonResponse({
        "status": "ok",
        "reserva": {
            "correlativo": corr,
            "fecha": str(fecha),
            "hora": str(hora),
            "rut_recurso": rut_recurso,
            "nombre_recurso": nombre_recurso,
            "especialidad": espec,
            "agenda": nombre_agenda,
            "establecimiento": establecimiento,
            "rut_paciente": rut_pac,
            "nombre_paciente": nom_pac,
        }
    }, status=201)

# -----------------------------------------------------------------------------
# 7) Listar reservas por correlativo (default)
# -----------------------------------------------------------------------------
@require_GET
@api_key_required
def api_interconsultas_reservas(request):
    corr = request.GET.get("correlativo")
    if not corr:
        return JsonResponse({"error": "Falta correlativo"}, status=400)

    with connection.cursor() as cur:
        cur.execute("""
            SELECT id, fecha, hora, rut_recurso, nombre_recurso, especialidad, agenda, establecimiento, created_at
            FROM reservas_agenda
            WHERE correlativo = %s
            ORDER BY created_at DESC
        """, [corr])
        rows = cur.fetchall()

    results = []
    for r in rows:
        results.append({
            "id": r[0],
            "fecha": str(r[1]),
            "hora": str(r[2]) if r[2] else None,
            "rut_recurso": r[3],
            "nombre_recurso": r[4],
            "especialidad": r[5],
            "agenda": r[6],
            "establecimiento": r[7],
            "created_at": r[8].isoformat() if hasattr(r[8], "isoformat") else str(r[8]),
        })
    return JsonResponse({"count": len(results), "results": results})
