from django.http import JsonResponse
from django.urls import include, path


def health(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("api/health", health),
    path("api/auth/", include("accounts.urls")),
    path("api/matches", include("matches.urls")),
]
