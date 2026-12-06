"""Utilidades de rede [SEC-33]."""

import ipaddress


def truncar_ip(ip: str | None) -> str:
    """Trunca o IP para /24 (IPv4) ou /48 (IPv6). Valor inválido → ``""``."""
    if not ip:
        return ""
    try:
        endereco = ipaddress.ip_address(ip.strip())
    except ValueError:
        return ""
    if isinstance(endereco, ipaddress.IPv6Address) and endereco.ipv4_mapped:
        endereco = endereco.ipv4_mapped
    prefixo = 24 if endereco.version == 4 else 48
    return str(ipaddress.ip_network(f"{endereco}/{prefixo}", strict=False))
