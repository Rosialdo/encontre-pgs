"""Formulários das páginas "privadas" funcionam com CSRF como num navegador real.

Regressão: com ``Referrer-Policy: no-referrer`` o navegador envia ``Origin: null``
no POST e o Django recusa (403). O cliente de teste não manda ``Origin`` sozinho,
então aqui ele é calculado como o navegador faria [SEC-09, SEC-23].
"""

import re

import pytest
from django.core import mail
from django.test import Client

from apps.contas.models import DispositivoTOTP, Papel, Usuario
from tests.conftest import entrar
from tests.factories import SENHA_PADRAO, criar_convite

pytestmark = pytest.mark.django_db


def _navegador():
    return Client(enforce_csrf_checks=True)


def _post_como_navegador(cliente, pagina, caminho, dados):
    """POST a partir de ``pagina``, com o Origin que o navegador mandaria."""
    origem = "null" if pagina["Referrer-Policy"] == "no-referrer" else "http://testserver"
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', pagina.content.decode())
    return cliente.post(
        caminho, {**dados, "csrfmiddlewaretoken": token.group(1)}, HTTP_ORIGIN=origem
    )


def test_aceitar_convite_no_navegador(igreja):
    _, token = criar_convite(Papel.LIDER, igreja, email="nav@exemplo.org")
    cliente = _navegador()
    cliente.get(f"/convite/{token}/")
    pagina = cliente.get("/convite/aceitar/")
    dados = {
        "nome": "Pessoa Fictícia",
        "senha1": SENHA_PADRAO,
        "senha2": SENHA_PADRAO,
        "aceito_termos": "on",
        "consentimento": "on",
    }
    resposta = _post_como_navegador(cliente, pagina, "/convite/aceitar/", dados)
    assert resposta.status_code == 302
    assert Usuario.objects.filter(email="nav@exemplo.org").exists()


def test_redefinir_senha_no_navegador(lider):
    cliente = _navegador()
    pagina = cliente.get("/senha/recuperar/")
    _post_como_navegador(cliente, pagina, "/senha/recuperar/", {"email": lider.email})
    token = re.search(r"/senha/redefinir/([\w-]+)/", mail.outbox[-1].body).group(1)
    cliente.get(f"/senha/redefinir/{token}/")
    pagina = cliente.get("/senha/redefinir/")
    nova = "uma senha nova bem comprida"
    resposta = _post_como_navegador(
        cliente, pagina, "/senha/redefinir/", {"senha1": nova, "senha2": nova}
    )
    assert resposta.status_code == 302
    lider.refresh_from_db()
    assert lider.check_password(nova)


def test_ativar_mfa_no_navegador(lider):
    cliente = _navegador()
    entrar(cliente, lider)
    pagina = cliente.get("/painel/seguranca/mfa/ativar/")
    dispositivo = DispositivoTOTP.objects.get(user=lider)
    codigo = dispositivo.codigo_para(dispositivo._intervalo_atual())
    resposta = _post_como_navegador(
        cliente, pagina, "/painel/seguranca/mfa/ativar/", {"codigo": codigo}
    )
    assert resposta.status_code == 200
    assert lider.mfa_ativo
