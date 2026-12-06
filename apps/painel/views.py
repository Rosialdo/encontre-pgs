"""Painel: início, convites e usuários, sempre com escopo no queryset [SEC-10].

Fora do escopo (inclusive papel sem acesso à tela) = 404, nunca 403.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.shortcuts import redirect, render
from django.views import View
from django.views.generic import FormView, ListView
from django.views.generic.detail import SingleObjectMixin

from apps.contas import servicos
from apps.contas.forms import FormularioConvite
from apps.contas.models import Convite, Usuario
from apps.contas.permissoes import convites_visiveis, papeis_convidaveis, usuarios_geriveis
from apps.core.mixins import PorEscopoMixin


@login_required
def inicio(request):
    contexto = {"gestor": bool(papeis_convidaveis(request.user))}
    return render(request, "painel/inicio.html", contexto)


class _SoGestores(LoginRequiredMixin):
    """Telas de Admin de Igreja e Coordenação; para o Líder, não existem (404)."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not papeis_convidaveis(request.user):
            raise Http404
        return super().dispatch(request, *args, **kwargs)


# --- Convites [RF-25, RF-41, RF-51] -----------------------------------------


class ConviteLista(_SoGestores, PorEscopoMixin, ListView):
    model = Convite
    template_name = "painel/convites.html"
    context_object_name = "convites"
    paginate_by = 50

    def filtrar_por_escopo(self, queryset):
        return queryset & convites_visiveis(self.request.user).select_related("igreja")


class ConviteNovo(_SoGestores, FormView):
    form_class = FormularioConvite
    template_name = "painel/convite_novo.html"

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "ator": self.request.user}

    def form_valid(self, form):
        dados = form.cleaned_data
        try:
            servicos.criar_convite(
                self.request.user, dados["email"], dados["papel"], dados["igreja"], self.request
            )
        except servicos.ErroConvite as erro:
            form.add_error(None, str(erro))
            return self.form_invalid(form)
        messages.success(self.request, "Convite enviado por e-mail. Ele vale por 72 horas.")
        return redirect("painel:convites")


class _AcaoConvite(_SoGestores, PorEscopoMixin, SingleObjectMixin, View):
    model = Convite
    http_method_names = ["post"]

    def filtrar_por_escopo(self, queryset):
        return queryset & convites_visiveis(self.request.user)

    def post(self, request, *args, **kwargs):
        convite = self.get_object()
        try:
            self.executar(convite)
        except servicos.ErroConvite as erro:
            messages.error(request, str(erro))
        return redirect("painel:convites")


class ConviteReenviar(_AcaoConvite):
    def executar(self, convite):
        servicos.reenviar_convite(self.request.user, convite, self.request)
        messages.success(self.request, "Convite reenviado com um link novo, válido por 72 horas.")


class ConviteRevogar(_AcaoConvite):
    def executar(self, convite):
        servicos.revogar_convite(self.request.user, convite, self.request)
        messages.success(self.request, "Convite revogado.")


# --- Usuários [RF-26, RF-41, RF-51] -----------------------------------------


class UsuarioLista(_SoGestores, PorEscopoMixin, ListView):
    model = Usuario
    template_name = "painel/usuarios.html"
    context_object_name = "usuarios"
    paginate_by = 50

    def filtrar_por_escopo(self, queryset):
        return (
            (queryset & usuarios_geriveis(self.request.user))
            .select_related("igreja")
            .order_by("-is_active", "nome")
        )


class UsuarioDesativar(_SoGestores, PorEscopoMixin, SingleObjectMixin, View):
    model = Usuario
    template_name = "painel/usuario_desativar.html"

    def filtrar_por_escopo(self, queryset):
        return queryset & usuarios_geriveis(self.request.user)

    def get(self, request, *args, **kwargs):
        alvo = self.get_object()
        return render(request, self.template_name, {"alvo": alvo})

    def post(self, request, *args, **kwargs):
        alvo = self.get_object()
        servicos.desativar_usuario(request.user, alvo, request)
        messages.success(request, "Usuário desativado. As sessões dele foram encerradas.")
        return redirect("painel:usuarios")
