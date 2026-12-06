"""Regras de convite, recuperação de senha e desativação [RF-20…26, RN-12].

As views só chamam estas funções; cada mudança de estado vai para a auditoria.
"""

from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.auditoria.servicos import registrar
from apps.contas import emails
from apps.contas.models import Convite, Papel, TokenRecuperacaoSenha, Usuario
from apps.contas.permissoes import pode_convidar, usuarios_geriveis
from apps.contas.sinais import usuario_desativado
from apps.core.tokens import gerar_token


class ErroConvite(Exception):
    """Convite não pode ser criado/alterado. A mensagem é segura para o usuário."""


def _normalizar_email(email: str) -> str:
    return (email or "").strip().lower()


def _detalhes_convite(convite) -> dict:
    return {"papel": convite.papel, "igreja": str(convite.igreja_id or "")}


def criar_convite(ator, email, papel, igreja, request=None) -> tuple[Convite, str]:
    """Cria o convite, audita e envia o e-mail. ``ator=None`` só para Coordenação (comando).

    Pelo comando (``ator=None``) não há e-mail: o link só aparece no terminal.
    """
    convite, token = _criar_convite(ator, email, papel, igreja, request)
    if ator is not None:
        emails.enviar_convite(convite, token)
    return convite, token


@transaction.atomic
def _criar_convite(ator, email, papel, igreja, request):
    if ator is None:
        if papel != Papel.COORDENACAO:
            raise PermissionDenied
    elif not pode_convidar(ator, papel, igreja):
        raise PermissionDenied
    email = _normalizar_email(email)
    if Usuario.objects.filter(email=email).exists():
        raise ErroConvite("Já existe uma conta com este e-mail.")
    agora = timezone.now()
    abertos = Convite.objects.select_for_update().filter(
        email=email, usado_em__isnull=True, revogado_em__isnull=True
    )
    for aberto in abertos:
        if aberto.expira_em > agora:
            raise ErroConvite(
                "Já existe um convite pendente para este e-mail. Reenvie ou revogue o atual."
            )
        # Expirado e ainda "aberto": fica revogado para liberar o e-mail (RN-12).
        aberto.revogado_em = agora
        aberto.save(update_fields=["revogado_em"])
    token, token_hash = gerar_token()
    try:
        with transaction.atomic():
            convite = Convite.objects.create(
                email=email,
                papel=papel,
                igreja=igreja,
                token_hash=token_hash,
                criado_em=agora,
                expira_em=agora + Convite.VALIDADE,
                criado_por=ator,
            )
    except IntegrityError as erro:
        raise ErroConvite("Já existe um convite pendente para este e-mail.") from erro
    detalhes = _detalhes_convite(convite)
    if ator is None:
        detalhes["origem"] = "comando"
    registrar(ator, "convite_criado", convite, detalhes, request)
    return convite, token


def reenviar_convite(ator, convite, request=None) -> str:
    """Gera um token novo (o anterior deixa de valer) e renova os 72 h [RF-25]."""
    convite, token = _renovar_token_convite(ator, convite, request)
    emails.enviar_convite(convite, token)
    return token


@transaction.atomic
def _renovar_token_convite(ator, convite, request):
    convite = Convite.objects.select_for_update().get(pk=convite.pk)
    if convite.usado_em or convite.revogado_em:
        raise ErroConvite("Este convite já foi usado ou revogado.")
    token, token_hash = gerar_token()
    agora = timezone.now()
    convite.token_hash = token_hash
    convite.expira_em = agora + Convite.VALIDADE
    convite.save(update_fields=["token_hash", "expira_em"])
    registrar(ator, "convite_reenviado", convite, _detalhes_convite(convite), request)
    return convite, token


@transaction.atomic
def revogar_convite(ator, convite, request=None) -> None:
    convite = Convite.objects.select_for_update().get(pk=convite.pk)
    if convite.usado_em or convite.revogado_em:
        raise ErroConvite("Este convite já foi usado ou revogado.")
    convite.revogado_em = timezone.now()
    convite.save(update_fields=["revogado_em"])
    registrar(ator, "convite_revogado", convite, _detalhes_convite(convite), request)


@transaction.atomic
def aceitar_convite(
    convite_id, *, nome, telefone, senha, termos_versao, consentimento_versao, request=None
) -> Usuario | None:
    """Cria a conta a partir de um convite ainda válido; ``None`` se não for mais válido."""
    convite = Convite.validos().select_for_update().filter(pk=convite_id).first()
    if convite is None or Usuario.objects.filter(email=convite.email).exists():
        return None
    agora = timezone.now()
    usuario = Usuario(
        email=convite.email,
        nome=nome,
        telefone=telefone,
        papel=convite.papel,
        igreja=convite.igreja,
        is_superuser=convite.papel == Papel.COORDENACAO,
        termos_versao=termos_versao,
        termos_aceitos_em=agora,
        consentimento_versao=consentimento_versao,
        consentimento_em=agora,
    )
    usuario.set_password(senha)
    usuario.full_clean(exclude=["password"])
    usuario.save()
    convite.usado_em = agora
    convite.save(update_fields=["usado_em"])
    registrar(
        usuario,
        "conta_criada",
        usuario,
        {
            "convite": str(convite.pk),
            "papel": usuario.papel,
            "termos_versao": termos_versao,
            "consentimento_versao": consentimento_versao,
        },
        request,
    )
    return usuario


def solicitar_recuperacao(email, request=None) -> None:
    """Sempre silenciosa: quem chama mostra a mesma resposta exista ou não a conta [SEC-08]."""
    usuario = Usuario.objects.filter(email=_normalizar_email(email), is_active=True).first()
    if usuario is None:
        return
    with transaction.atomic():
        # Pedir um novo token invalida os anteriores.
        TokenRecuperacaoSenha.objects.filter(usuario=usuario, usado_em__isnull=True).delete()
        token, token_hash = gerar_token()
        agora = timezone.now()
        TokenRecuperacaoSenha.objects.create(
            usuario=usuario,
            token_hash=token_hash,
            criado_em=agora,
            expira_em=agora + TokenRecuperacaoSenha.VALIDADE,
        )
        registrar(None, "recuperacao_senha_solicitada", usuario, {}, request)
    emails.enviar_recuperacao(usuario, token)


@transaction.atomic
def redefinir_senha(token_id, nova_senha, request=None) -> Usuario | None:
    token = TokenRecuperacaoSenha.validos().select_for_update().filter(pk=token_id).first()
    if token is None:
        return None
    usuario = token.usuario
    usuario.set_password(nova_senha)
    usuario.versao_sessao += 1  # derruba todas as sessões abertas
    usuario.save(update_fields=["password", "versao_sessao"])
    token.usado_em = timezone.now()
    token.save(update_fields=["usado_em"])
    TokenRecuperacaoSenha.objects.filter(usuario=usuario, usado_em__isnull=True).delete()
    registrar(None, "senha_redefinida", usuario, {}, request)
    return usuario


@transaction.atomic
def desativar_usuario(ator, alvo, request=None) -> Usuario:
    """Desativa sem apagar [RF-26]. PGs do líder: pausados no M3 (RN-07) via sinal."""
    alvo = usuarios_geriveis(ator).select_for_update().filter(pk=alvo.pk).first()
    if alvo is None:
        raise PermissionDenied
    if not alvo.is_active:
        return alvo
    alvo.is_active = False
    alvo.desativado_em = timezone.now()
    alvo.versao_sessao += 1
    alvo.save(update_fields=["is_active", "desativado_em", "versao_sessao"])
    TokenRecuperacaoSenha.objects.filter(usuario=alvo, usado_em__isnull=True).delete()
    registrar(ator, "usuario_desativado", alvo, {"papel": alvo.papel}, request)
    usuario_desativado.send(sender=Usuario, usuario=alvo, ator=ator)
    return alvo
