"""Truncamento de IP para a auditoria [SEC-33]."""

import pytest

from apps.core.rede import truncar_ip


@pytest.mark.parametrize(
    ("ip", "esperado"),
    [
        ("200.129.45.201", "200.129.45.0/24"),
        ("10.0.0.1", "10.0.0.0/24"),
        ("::ffff:200.129.45.201", "200.129.45.0/24"),
    ],
)
def test_truncar_ipv4_para_24(ip, esperado):
    assert truncar_ip(ip) == esperado


@pytest.mark.parametrize(
    ("ip", "esperado"),
    [
        ("2804:14c:65a1:4321:abcd:1234:5678:9abc", "2804:14c:65a1::/48"),
        ("2001:db8::1", "2001:db8::/48"),
    ],
)
def test_truncar_ipv6_para_48(ip, esperado):
    assert truncar_ip(ip) == esperado


@pytest.mark.parametrize("ip", [None, "", "não-é-ip", "999.1.1.1", "200.129.45.201/24"])
def test_truncar_ip_invalido(ip):
    assert truncar_ip(ip) == ""


# --- IP real do cliente atrás do proxy [SEC-06, SEC-33] ----------------------

from django.test import RequestFactory, override_settings  # noqa: E402

from apps.core.rede import ip_do_cliente  # noqa: E402


def _req(remoto="172.18.0.5", encaminhado=None):
    extras = {"HTTP_X_FORWARDED_FOR": encaminhado} if encaminhado is not None else {}
    return RequestFactory().get("/", REMOTE_ADDR=remoto, **extras)


@override_settings(NUM_PROXIES=0)
def test_sem_proxy_ignora_x_forwarded_for():
    assert ip_do_cliente(_req("200.1.2.3", "9.9.9.9")) == "200.1.2.3"


@override_settings(NUM_PROXIES=1)
def test_um_proxy_usa_o_ultimo_endereco():
    assert ip_do_cliente(_req(encaminhado="200.1.2.3")) == "200.1.2.3"


@override_settings(NUM_PROXIES=1)
def test_cliente_nao_forja_o_ip_pela_esquerda():
    # O cliente mandou "1.1.1.1" no cabeçalho; o proxy acrescentou o IP real.
    assert ip_do_cliente(_req(encaminhado="1.1.1.1, 200.1.2.3")) == "200.1.2.3"


@override_settings(NUM_PROXIES=1)
@pytest.mark.parametrize("encaminhado", [None, "", "lixo"])
def test_cabecalho_ausente_ou_invalido_volta_ao_remote_addr(encaminhado):
    assert ip_do_cliente(_req("172.18.0.5", encaminhado)) == "172.18.0.5"
