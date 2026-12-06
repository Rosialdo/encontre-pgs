import pytest
from django.core.cache import cache
from django_otp import DEVICE_ID_SESSION_KEY

from apps.contas.models import DispositivoTOTP
from tests.factories import (
    AdminIgrejaFactory,
    CoordenacaoFactory,
    IgrejaFactory,
    LiderFactory,
    ativar_mfa,
)


@pytest.fixture(autouse=True)
def _cache_limpo():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def igreja(db):
    return IgrejaFactory()


@pytest.fixture
def outra_igreja(db):
    return IgrejaFactory()


@pytest.fixture
def lider(igreja):
    return LiderFactory(igreja=igreja)


@pytest.fixture
def admin_igreja(igreja):
    usuario = AdminIgrejaFactory(igreja=igreja)
    ativar_mfa(usuario)
    return usuario


@pytest.fixture
def coordenacao(db):
    usuario = CoordenacaoFactory()
    ativar_mfa(usuario)
    return usuario


def entrar(client, usuario, verificado=True):
    """Login direto no cliente de teste; com MFA, marca a sessão como verificada."""
    client.force_login(usuario, backend="django.contrib.auth.backends.ModelBackend")
    dispositivo = DispositivoTOTP.objects.filter(user=usuario, confirmed=True).first()
    if verificado and dispositivo is not None:
        sessao = client.session
        sessao[DEVICE_ID_SESSION_KEY] = dispositivo.persistent_id
        sessao.save()
    return client


@pytest.fixture
def entrar_como(client):
    def _entrar(usuario, verificado=True):
        return entrar(client, usuario, verificado)

    return _entrar
