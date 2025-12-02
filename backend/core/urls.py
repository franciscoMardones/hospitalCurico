from django.urls import path
from .views import (
    api_root,
    api_interconsultas_features,
    api_agenda_disponibilidad,
    api_agenda_proxima,
    api_metrics_resumen,
    api_interconsultas_sugerencias,
    api_interconsultas_agendar,
    api_interconsultas_reservas,
)

urlpatterns = [
    path("", api_root, name="api_root"),
    path("api/interconsultas/features", api_interconsultas_features, name="api_interconsultas_features"),
    path("api/agenda/disponibilidad", api_agenda_disponibilidad, name="api_agenda_disponibilidad"),
    path("api/agenda/proxima", api_agenda_proxima, name="api_agenda_proxima"),
    path("api/metrics/resumen", api_metrics_resumen, name="api_metrics_resumen"),
    path("api/interconsultas/sugerencias", api_interconsultas_sugerencias, name="api_interconsultas_sugerencias"),
    path("api/interconsultas/agendar", api_interconsultas_agendar, name="api_interconsultas_agendar"),
    path("api/interconsultas/reservas", api_interconsultas_reservas, name="api_interconsultas_reservas"),
]
