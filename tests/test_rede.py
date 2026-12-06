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
