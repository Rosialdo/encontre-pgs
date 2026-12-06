from django.urls import path

from apps.painel import views

app_name = "painel"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("convites/", views.ConviteLista.as_view(), name="convites"),
    path("convites/novo/", views.ConviteNovo.as_view(), name="convite_novo"),
    path("convites/<uuid:pk>/reenviar/", views.ConviteReenviar.as_view(), name="convite_reenviar"),
    path("convites/<uuid:pk>/revogar/", views.ConviteRevogar.as_view(), name="convite_revogar"),
    path("usuarios/", views.UsuarioLista.as_view(), name="usuarios"),
    path(
        "usuarios/<uuid:pk>/desativar/",
        views.UsuarioDesativar.as_view(),
        name="usuario_desativar",
    ),
]
