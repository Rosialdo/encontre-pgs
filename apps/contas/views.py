"""Views de autenticação, convite, recuperação de senha e segurança da conta.

Links com token (convite, recuperação) seguem o padrão do Django: o GET com
token grava o id na sessão e redireciona para uma URL sem token, para que ele
não vaze por Referer, histórico ou logs de acesso [SEC-09].
"""

import base64
import io
from urllib.parse import quote, urlencode

import qrcode
import qrcode.image.svg
from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django_otp import DEVICE_ID_SESSION_KEY
from django_otp import login as otp_login

from apps.auditoria.models import RegistroAuditoria
from apps.auditoria.servicos import registrar
from apps.contas import servicos
from apps.contas.forms import (
    FormularioAceitarConvite,
    FormularioAtivarMFA,
    FormularioCodigoMFA,
    FormularioDesativarMFA,
    FormularioEntrar,
    FormularioRecuperarSenha,
    FormularioRedefinirSenha,
    FormularioTrocarSenha,
)
from apps.contas.models import (
    Convite,
    DispositivoRecuperacao,
    DispositivoTOTP,
    TokenRecuperacaoSenha,
)
from apps.privacidade.textos import texto_vigente, versao_vigente

SESSAO_CONVITE = "contas_convite_id"
SESSAO_RECUPERACAO = "contas_recuperacao_id"
EMISSOR_TOTP = "Mapa de PGs BV"
BACKEND_PADRAO = "django.contrib.auth.backends.ModelBackend"


def _privado(resposta):
    """Páginas com token, segredo ou códigos: sem cache e sem Referer para fora.

    ``same-origin`` e não ``no-referrer``: com ``no-referrer`` o navegador envia
    ``Origin: null`` no POST do formulário e o CSRF do Django o recusa (403).
    """
    resposta.headers["Cache-Control"] = "no-store"
    resposta.headers["Referrer-Policy"] = "same-origin"
    return resposta


def _proximo(request, padrao="painel:inicio"):
    destino = request.POST.get("next") or request.GET.get("next")
    if destino and url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return destino
    return reverse(padrao)


# --- Entrar / sair ---------------------------------------------------------


class Entrar(LoginView):
    template_name = "contas/entrar.html"
    authentication_form = FormularioEntrar
    redirect_authenticated_user = True


class Sair(LogoutView):
    next_page = "/"


@never_cache
@login_required
def mfa_verificar(request):
    """Segunda etapa do login: código TOTP ou de recuperação [RF-22, SEC-05]."""
    usuario = request.user
    totp = DispositivoTOTP.objects.filter(user=usuario, confirmed=True).first()
    if totp is None or request.user.is_verified():
        return redirect(_proximo(request))
    form = FormularioCodigoMFA(request.POST or None)
    if request.method == "POST" and form.is_valid():
        codigo = form.cleaned_data["codigo"]
        dispositivo = None
        if totp.verify_token(codigo):
            dispositivo = totp
        else:
            recuperacao = DispositivoRecuperacao.objects.filter(
                user=usuario, confirmed=True
            ).first()
            if recuperacao is not None and recuperacao.verify_token(codigo):
                dispositivo = recuperacao
        if dispositivo is not None:
            otp_login(request, dispositivo)
            request.session.cycle_key()  # nova chave de sessão após o 2º fator [SEC-07]
            if dispositivo is totp:
                registrar(usuario, "mfa_verificado", usuario, {"metodo": "totp"}, request)
            else:
                registrar(
                    usuario,
                    "codigo_recuperacao_usado",
                    usuario,
                    {"restantes": dispositivo.restantes()},
                    request,
                )
                messages.warning(
                    request,
                    "Você usou um código de recuperação. Restam "
                    f"{dispositivo.restantes()}. Gere novos códigos em Segurança.",
                )
            return redirect(_proximo(request))
        registrar(usuario, "mfa_falha", usuario, {}, request)
        form.add_error("codigo", "Código inválido. Se errou várias vezes, aguarde um pouco.")
    return render(request, "contas/mfa_verificar.html", {"form": form, "next": _proximo(request)})


# --- Convite [RF-20, RF-21] -------------------------------------------------


def _convite_invalido(request):
    return _privado(render(request, "contas/convite_invalido.html"))


@never_cache
def convite(request, token):
    convite = Convite.buscar_valido(token)
    if convite is None:
        return _convite_invalido(request)
    request.session[SESSAO_CONVITE] = str(convite.pk)
    return _privado(redirect("contas:convite_aceitar"))


@never_cache
def convite_aceitar(request):
    convite_id = request.session.get(SESSAO_CONVITE)
    convite = Convite.validos().filter(pk=convite_id).first() if convite_id else None
    if convite is None:
        return _convite_invalido(request)
    form = FormularioAceitarConvite(request.POST or None, convite=convite)
    if request.method == "POST" and form.is_valid():
        dados = form.cleaned_data
        usuario = servicos.aceitar_convite(
            convite.pk,
            nome=dados["nome"],
            telefone=dados["telefone"],
            senha=dados["senha1"],
            termos_versao=versao_vigente("termos"),
            consentimento_versao=versao_vigente("consentimento"),
            request=request,
        )
        if usuario is None:
            return _convite_invalido(request)
        request.session.pop(SESSAO_CONVITE, None)
        login(request, usuario, backend=BACKEND_PADRAO)
        if usuario.mfa_obrigatorio:
            messages.info(
                request, "Conta criada. Para continuar, ative a verificação em duas etapas."
            )
        else:
            messages.success(
                request,
                "Conta criada. Recomendamos ativar a verificação em duas etapas em Segurança.",
            )
        return redirect("painel:inicio")
    contexto = {
        "form": form,
        "convite": convite,
        "termos": texto_vigente("termos"),
        "consentimento": texto_vigente("consentimento"),
    }
    return _privado(render(request, "contas/convite_aceitar.html", contexto))


# --- Recuperação de senha [RF-23] -------------------------------------------


@never_cache
def recuperar_senha(request):
    form = FormularioRecuperarSenha(request.POST or None)
    if request.method == "POST" and form.is_valid():
        servicos.solicitar_recuperacao(form.cleaned_data["email"], request)
        return render(request, "contas/recuperar_senha_enviado.html")
    return render(request, "contas/recuperar_senha.html", {"form": form})


def _link_recuperacao_invalido(request):
    return _privado(render(request, "contas/recuperacao_invalida.html"))


@never_cache
def redefinir_senha_token(request, token):
    registro = TokenRecuperacaoSenha.buscar_valido(token)
    if registro is None:
        return _link_recuperacao_invalido(request)
    request.session[SESSAO_RECUPERACAO] = str(registro.pk)
    return _privado(redirect("contas:redefinir_senha"))


@never_cache
def redefinir_senha(request):
    token_id = request.session.get(SESSAO_RECUPERACAO)
    registro = TokenRecuperacaoSenha.validos().filter(pk=token_id).first() if token_id else None
    if registro is None:
        return _link_recuperacao_invalido(request)
    form = FormularioRedefinirSenha(request.POST or None, usuario=registro.usuario)
    if request.method == "POST" and form.is_valid():
        usuario = servicos.redefinir_senha(registro.pk, form.cleaned_data["senha1"], request)
        request.session.pop(SESSAO_RECUPERACAO, None)
        if usuario is None:
            return _link_recuperacao_invalido(request)
        messages.success(request, "Senha redefinida. Entre com a nova senha.")
        return redirect("contas:entrar")
    return _privado(render(request, "contas/redefinir_senha.html", {"form": form}))


# --- Segurança da conta [RF-22, RF-24, SEC-05] ------------------------------


@never_cache
@login_required
def seguranca(request):
    usuario = request.user
    recuperacao = DispositivoRecuperacao.objects.filter(user=usuario, confirmed=True).first()
    acessos = RegistroAuditoria.objects.filter(ator=usuario, acao="login")[:10]
    contexto = {
        "mfa_ativo": usuario.mfa_ativo,
        "codigos_restantes": recuperacao.restantes() if recuperacao else 0,
        "acessos": acessos,
    }
    return render(request, "contas/seguranca.html", contexto)


def _qr_svg_data_uri(texto: str) -> str:
    imagem = qrcode.make(texto, image_factory=qrcode.image.svg.SvgPathImage, box_size=10)
    saida = io.BytesIO()
    imagem.save(saida)
    return "data:image/svg+xml;base64," + base64.b64encode(saida.getvalue()).decode()


def _uri_otpauth(usuario, segredo_hex: str) -> tuple[str, str]:
    b32 = base64.b32encode(bytes.fromhex(segredo_hex)).decode().rstrip("=")
    rotulo = quote(f"{EMISSOR_TOTP}:{usuario.email}")
    parametros = urlencode(
        {"secret": b32, "issuer": EMISSOR_TOTP, "algorithm": "SHA1", "digits": 6, "period": 30}
    )
    return f"otpauth://totp/{rotulo}?{parametros}", b32


def _mostrar_codigos(request, codigos):
    return _privado(render(request, "contas/mfa_codigos.html", {"codigos": codigos}))


@never_cache
@login_required
def mfa_ativar(request):
    usuario = request.user
    if usuario.mfa_ativo:
        return redirect("contas:seguranca")
    dispositivo, _ = DispositivoTOTP.objects.get_or_create(
        user=usuario,
        defaults={
            "name": "Aplicativo autenticador",
            "confirmed": False,
            "segredo": DispositivoTOTP.gerar_segredo(),
        },
    )
    form = FormularioAtivarMFA(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if dispositivo.verify_token(form.cleaned_data["codigo"]):
            with transaction.atomic():
                dispositivo.confirmed = True
                dispositivo.save(update_fields=["confirmed"])
                recuperacao, _ = DispositivoRecuperacao.objects.get_or_create(
                    user=usuario, defaults={"name": "Códigos de recuperação", "confirmed": True}
                )
                codigos = recuperacao.gerar_codigos()
                registrar(usuario, "mfa_ativado", usuario, {}, request)
            otp_login(request, dispositivo)
            request.session.cycle_key()
            return _mostrar_codigos(request, codigos)
        form.add_error("codigo", "Código inválido. Confira o horário do celular e tente de novo.")
    uri, segredo_b32 = _uri_otpauth(usuario, dispositivo.segredo)
    contexto = {"form": form, "qr": _qr_svg_data_uri(uri), "segredo_b32": segredo_b32}
    return _privado(render(request, "contas/mfa_ativar.html", contexto))


@never_cache
@login_required
@require_POST
def mfa_codigos(request):
    usuario = request.user
    if not usuario.mfa_ativo:
        return redirect("contas:seguranca")
    recuperacao, _ = DispositivoRecuperacao.objects.get_or_create(
        user=usuario, defaults={"name": "Códigos de recuperação", "confirmed": True}
    )
    codigos = recuperacao.gerar_codigos()
    registrar(usuario, "codigos_recuperacao_gerados", usuario, {}, request)
    return _mostrar_codigos(request, codigos)


@never_cache
@login_required
def mfa_desativar(request):
    usuario = request.user
    totp = DispositivoTOTP.objects.filter(user=usuario, confirmed=True).first()
    if usuario.mfa_obrigatorio or totp is None:
        messages.error(request, "A verificação em duas etapas é obrigatória para o seu papel.")
        return redirect("contas:seguranca")
    form = FormularioDesativarMFA(request.POST or None, usuario=usuario, dispositivo=totp)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            nova = form.cleaned_data.get("senha1")
            if nova:
                usuario.set_password(nova)
                usuario.save(update_fields=["password"])
                registrar(usuario, "senha_alterada", usuario, {}, request)
            DispositivoTOTP.objects.filter(user=usuario).delete()
            DispositivoRecuperacao.objects.filter(user=usuario).delete()
            registrar(usuario, "mfa_desativado", usuario, {}, request)
        request.session.pop(DEVICE_ID_SESSION_KEY, None)
        update_session_auth_hash(request, usuario)
        messages.success(request, "Verificação em duas etapas desativada.")
        return redirect("contas:seguranca")
    return render(request, "contas/mfa_desativar.html", {"form": form})


@never_cache
@login_required
def senha_trocar(request):
    usuario = request.user
    form = FormularioTrocarSenha(request.POST or None, usuario=usuario)
    if request.method == "POST" and form.is_valid():
        usuario.set_password(form.cleaned_data["senha1"])
        usuario.save(update_fields=["password"])
        update_session_auth_hash(request, usuario)  # mantém esta sessão; derruba as outras
        registrar(usuario, "senha_alterada", usuario, {}, request)
        messages.success(request, "Senha alterada. As outras sessões foram encerradas.")
        return redirect("contas:seguranca")
    return render(request, "contas/senha_trocar.html", {"form": form})


@login_required
@require_POST
def sessoes_encerrar(request):
    usuario = request.user
    usuario.encerrar_todas_as_sessoes()
    update_session_auth_hash(request, usuario)
    registrar(usuario, "sessoes_encerradas", usuario, {}, request)
    messages.success(request, "As outras sessões foram encerradas.")
    return redirect("contas:seguranca")
