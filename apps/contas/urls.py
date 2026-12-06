from django.urls import path

from apps.contas import views

app_name = "contas"

urlpatterns = [
    path("entrar/", views.Entrar.as_view(), name="entrar"),
    path("entrar/verificacao/", views.mfa_verificar, name="mfa_verificar"),
    path("sair/", views.Sair.as_view(), name="sair"),
    path("convite/aceitar/", views.convite_aceitar, name="convite_aceitar"),
    path("convite/<str:token>/", views.convite, name="convite"),
    path("senha/recuperar/", views.recuperar_senha, name="recuperar_senha"),
    path("senha/redefinir/", views.redefinir_senha, name="redefinir_senha"),
    path(
        "senha/redefinir/<str:token>/",
        views.redefinir_senha_token,
        name="redefinir_senha_token",
    ),
    path("painel/seguranca/", views.seguranca, name="seguranca"),
    path("painel/seguranca/mfa/ativar/", views.mfa_ativar, name="mfa_ativar"),
    path("painel/seguranca/mfa/codigos/", views.mfa_codigos, name="mfa_codigos"),
    path("painel/seguranca/mfa/desativar/", views.mfa_desativar, name="mfa_desativar"),
    path("painel/seguranca/senha/", views.senha_trocar, name="senha_trocar"),
    path("painel/seguranca/sessoes/encerrar/", views.sessoes_encerrar, name="sessoes_encerrar"),
]
