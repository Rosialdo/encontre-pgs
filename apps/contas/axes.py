"""Integração com o django-axes [SEC-06, SEC-08, LGPD-13].

Bloqueio por conta + IP: 5 falhas em 15 min bloqueiam por 15 min; cada novo
bloqueio da mesma combinação dobra o tempo, até 24 h. O histórico zera 24 h
depois do fim do último bloqueio.
"""

import hashlib
from datetime import timedelta

from django.db import transaction
from django.shortcuts import render
from django.utils import timezone

from apps.core.pii import mascarar
from apps.core.rede import truncar_ip

BLOQUEIO_BASE = timedelta(minutes=15)
BLOQUEIO_MAXIMO = timedelta(hours=24)
ESQUECER_APOS = timedelta(hours=24)


def normalizar_usuario(request, credentials) -> str:
    """AXES_USERNAME_CALLABLE: o mesmo e-mail com outra caixa não burla o limite."""
    credenciais = credentials or {}
    bruto = credenciais.get("username")
    if bruto is None and request is not None:
        bruto = request.POST.get("username", "")
    return (bruto or "").strip().lower()


def chave(email: str, ip: str) -> str:
    return hashlib.sha256(f"{(email or '').lower()}|{ip or ''}".encode()).hexdigest()


def duracao(bloqueios: int) -> timedelta:
    """1º bloqueio: 15 min; depois dobra a cada bloqueio, até 24 h."""
    if bloqueios <= 1:
        return BLOQUEIO_BASE
    return min(BLOQUEIO_BASE * (2 ** (bloqueios - 1)), BLOQUEIO_MAXIMO)


def _historico(request):
    from apps.contas.models import HistoricoBloqueio

    email = normalizar_usuario(request, getattr(request, "axes_credentials", None))
    ip = getattr(request, "axes_ip_address", "") or ""
    return HistoricoBloqueio.objects.filter(chave=chave(email, ip)).first()


def _bloqueios_vigentes(historico, agora) -> int:
    if historico is None:
        return 0
    fim = historico.ultimo_bloqueio_em + duracao(historico.bloqueios)
    if agora >= fim + ESQUECER_APOS:
        return 0
    return historico.bloqueios


def tempo_de_bloqueio(request=None) -> timedelta:
    """AXES_COOLOFF_TIME: janela de contagem e duração do bloqueio atual."""
    if request is None:
        return BLOQUEIO_BASE
    return duracao(_bloqueios_vigentes(_historico(request), timezone.now()))


def registrar_bloqueio(request, username) -> bool:
    """Chamado no sinal ``user_locked_out``. Devolve ``True`` se foi um bloqueio novo."""
    from apps.contas.models import HistoricoBloqueio

    agora = timezone.now()
    email = (username or "").strip().lower()
    ip = getattr(request, "axes_ip_address", "") or ""
    with transaction.atomic():
        historico, criado = HistoricoBloqueio.objects.select_for_update().get_or_create(
            chave=chave(email, ip), defaults={"bloqueios": 1, "ultimo_bloqueio_em": agora}
        )
        if criado:
            return True
        vigentes = _bloqueios_vigentes(historico, agora)
        if vigentes and agora < historico.ultimo_bloqueio_em + duracao(vigentes):
            return False  # nova falha durante o mesmo bloqueio: não conta como outro
        historico.bloqueios = vigentes + 1
        historico.ultimo_bloqueio_em = agora
        historico.save(update_fields=["bloqueios", "ultimo_bloqueio_em"])
        return True


def descrever_cliente(username, ip_address, user_agent, path_info, request) -> str:
    """AXES_CLIENT_STR_CALLABLE: o log do axes nunca leva e-mail ou IP completos."""
    return f"{{conta: {mascarar(username) or '-'}, ip: {truncar_ip(ip_address) or '-'}}}"


def resposta_bloqueio(request, credentials, *args, **kwargs):
    """AXES_LOCKOUT_CALLABLE: mensagem genérica, igual para e-mail existente ou não."""
    from apps.contas.forms import FormularioEntrar

    return render(
        request,
        "contas/entrar.html",
        {"form": FormularioEntrar(request), "bloqueado": True},
        status=429,
    )
