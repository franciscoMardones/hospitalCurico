from django.urls import path, include

urlpatterns = [
    # ... admin y otros
    path("", include("core.urls")),
]
