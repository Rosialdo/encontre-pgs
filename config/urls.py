from django.conf import settings
from django.contrib import admin
from django.urls import include, path

# Não existe rota pública de cadastro: contas só nascem via Convite [RF-20].
urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("", include("apps.contas.urls")),
    path("painel/", include("apps.painel.urls")),
    path("", include("apps.privacidade.urls")),
    path("", include("apps.publico.urls")),
]
