"""``registrar()``: ponto único de escrita da auditoria [CLAUDE §6.8, SEC-33, LGPD-13]."""

from apps.auditoria.models import RegistroAuditoria
from apps.core.pii import RE_EMAIL_EM_TEXTO
from apps.core.rede import ip_do_cliente, truncar_ip

# Chaves que nunca podem aparecer nos detalhes (dados pessoais ou segredos).
CHAVES_PROIBIDAS = frozenset(
    {
        "email",
        "e-mail",
        "telefone",
        "nome",
        "endereco",
        "endereco_exato",
        "ponto_exato",
        "mensagem",
        "senha",
        "password",
        "token",
        "link",
        "codigo",
        "segredo",
    }
)


class DetalhesComPII(ValueError):
    """Os detalhes da auditoria contêm dado pessoal ou segredo."""


def _verificar_detalhes(valor, caminho="detalhes"):
    if isinstance(valor, dict):
        for chave, item in valor.items():
            if str(chave).lower() in CHAVES_PROIBIDAS:
                raise DetalhesComPII(f"Chave proibida na auditoria: {caminho}.{chave}")
            _verificar_detalhes(item, f"{caminho}.{chave}")
    elif isinstance(valor, list | tuple):
        for indice, item in enumerate(valor):
            _verificar_detalhes(item, f"{caminho}[{indice}]")
    elif isinstance(valor, str) and RE_EMAIL_EM_TEXTO.search(valor):
        raise DetalhesComPII(f"E-mail em {caminho}")


def registrar(ator, acao, objeto=None, detalhes=None, request=None) -> RegistroAuditoria:
    """Insere um registro de auditoria.

    ``ator``: usuário ou ``None`` (sistema / anônimo). ``objeto``: instância de
    modelo (guarda só tipo e id). ``detalhes``: dicionário **sem PII**; chaves
    pessoais e e-mails levantam ``DetalhesComPII``. ``request``: só para o IP,
    que é gravado truncado (/24, /48).
    """
    detalhes = dict(detalhes or {})
    _verificar_detalhes(detalhes)
    if ator is not None and not getattr(ator, "is_authenticated", False):
        ator = None
    objeto_tipo = objeto_id = ""
    if objeto is not None:
        objeto_tipo = objeto._meta.label_lower
        objeto_id = str(objeto.pk)
    ip = truncar_ip(ip_do_cliente(request)) if request is not None else ""
    return RegistroAuditoria.objects.create(
        ator=ator,
        acao=acao,
        objeto_tipo=objeto_tipo,
        objeto_id=objeto_id,
        detalhes=detalhes,
        ip_truncado=ip,
    )
