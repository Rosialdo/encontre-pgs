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


def ip_do_cliente(request) -> str:
    """IP real do cliente atrás de ``settings.NUM_PROXIES`` proxies confiáveis.

    Com ``NUM_PROXIES = 0`` usa ``REMOTE_ADDR``. Com N proxies, usa o N-ésimo
    endereço a partir da direita do ``X-Forwarded-For`` (os da esquerda podem ter
    sido forjados pelo cliente). Sem o cabeçalho, volta ao ``REMOTE_ADDR``.
    """
    from django.conf import settings

    remoto = request.META.get("REMOTE_ADDR", "") or ""
    proxies = getattr(settings, "NUM_PROXIES", 0)
    if proxies <= 0:
        return remoto
    encaminhado = request.META.get("HTTP_X_FORWARDED_FOR", "")
    enderecos = [e.strip() for e in encaminhado.split(",") if e.strip()]
    if len(enderecos) < proxies:
        return remoto
    candidato = enderecos[-proxies]
    try:
        ipaddress.ip_address(candidato)
    except ValueError:
        return remoto
    return candidato
