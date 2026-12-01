from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.http import HttpResponse
from django.views.generic import View
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


class AppView(View):
    """La web es la de Next.js en Cloudflare Pages; aquí solo vive la API."""

    def get(self, request, *args, **kwargs):
        return HttpResponse(
            f'Foráneo en apuros API. La web está en <a href="{settings.APP_URL}">{settings.APP_URL}</a>.',
            content_type="text/html",
        )


urlpatterns = [
    path("", AppView.as_view(), name="app"),
    path("admin/", admin.site.urls),
    path("api/auth/", include("cuentas.urls")),
    path("api/", include("catalogo.urls")),
    path("api/", include("pro.urls")),
    path("api/", include("salud.urls")),
    path("api/", include("despensa.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
]
