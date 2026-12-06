"""Escopo por papel para convites e usuários [SEC-10, RBAC §4.1].

Todo queryset do painel sai daqui. Fora do escopo = invisível (404).
"""

from apps.contas.models import Convite, Papel, Usuario


def papeis_convidaveis(ator) -> list[str]:
    """Coordenação convida Admin de Igreja e Líder; Admin de Igreja só Líder.

    Coordenação só nasce pelo comando ``criar_coordenacao``.
    """
    if ator is None or not ator.is_authenticated or not ator.is_active:
        return []
    if ator.papel == Papel.COORDENACAO:
        return [Papel.ADMIN_IGREJA, Papel.LIDER]
    if ator.papel == Papel.ADMIN_IGREJA:
        return [Papel.LIDER]
    return []


def pode_convidar(ator, papel, igreja) -> bool:
    if ator is None:
        return False
    if papel not in papeis_convidaveis(ator):
        return False
    if igreja is None or not igreja.ativa:
        return False
    if ator.papel == Papel.ADMIN_IGREJA:
        return igreja.pk == ator.igreja_id
    return True


def convites_visiveis(ator):
    if not papeis_convidaveis(ator):
        return Convite.objects.none()
    if ator.papel == Papel.COORDENACAO:
        return Convite.objects.all()
    return Convite.objects.filter(igreja_id=ator.igreja_id, papel=Papel.LIDER)


def usuarios_geriveis(ator):
    """Quem o ator pode ver na gestão e desativar."""
    if ator is None or not ator.is_authenticated or not ator.is_active:
        return Usuario.objects.none()
    if ator.papel == Papel.COORDENACAO:
        return Usuario.objects.exclude(pk=ator.pk)
    if ator.papel == Papel.ADMIN_IGREJA:
        return Usuario.objects.filter(igreja_id=ator.igreja_id, papel=Papel.LIDER)
    return Usuario.objects.none()
