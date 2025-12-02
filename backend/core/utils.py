# core/utils.py
from functools import wraps
from django.http import JsonResponse
from django.conf import settings
from datetime import datetime

def parse_date_safe(s: str):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except Exception:
        return None

def get_limited_page_size(request, default=50, max_size=200):
    try:
        size = int(request.GET.get("page_size", default))
    except ValueError:
        size = default
    size = max(1, min(size, max_size))
    return size

def api_key_required(view_func):
    """Requiere header X-API-KEY si settings.REQUIRE_API_KEY=True."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if getattr(settings, "REQUIRE_API_KEY", False):
            incoming = request.headers.get("X-API-KEY")
            valid = getattr(settings, "API_KEY", None)
            if not valid or incoming != valid:
                return JsonResponse({"error": "API key inválida o ausente."}, status=401)
        return view_func(request, *args, **kwargs)
    return _wrapped
