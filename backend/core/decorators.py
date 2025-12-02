# core/decorators.py
from functools import wraps
from django.http import JsonResponse
from django.conf import settings

def api_key_required(view_func):
    """
    Valida la cabecera X-API-KEY contra settings.API_KEY.
    Si no está configurada API_KEY, no bloquea (modo desarrollo).
    """
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        expected = getattr(settings, "API_KEY", None)
        if not expected:
            # Si no hay API_KEY configurada, no exigirla (dev).
            return view_func(request, *args, **kwargs)
        given = request.headers.get("X-API-KEY") or request.GET.get("api_key")
        if given != expected:
            return JsonResponse({"error": "Unauthorized: missing/invalid API key"}, status=401)
        return view_func(request, *args, **kwargs)
    return _wrapped
