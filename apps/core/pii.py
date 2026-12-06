"""Mascaramento de dados pessoais para logs e mensagens internas [LGPD-13].

Nunca registre e-mail, telefone, endereço, nome ou mensagem em claro:
passe o valor por ``mascarar()`` antes.
"""

import re

_RE_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_RE_TELEFONE = re.compile(r"^\+?[\d\s().-]+$")
_MIN_DIGITOS_TELEFONE = 8


def _mascarar_email(valor: str) -> str:
    local, dominio = valor.split("@", 1)
    nome_dominio, _, sufixo = dominio.partition(".")
    return f"{local[0]}***@{nome_dominio[0]}***.{sufixo}"


def _mascarar_telefone(digitos: str) -> str:
    return "*" * (len(digitos) - 2) + digitos[-2:]


def _mascarar_texto(valor: str) -> str:
    return " ".join(f"{palavra[0]}***" for palavra in valor.split() if palavra[0].isalpha())


def mascarar(valor: object) -> str:
    """Devolve uma versão mascarada de e-mail, telefone ou texto livre.

    - e-mail: ``joao.silva@gmail.com`` → ``j***@g***.com``
    - telefone: mantém só os 2 últimos dígitos
    - texto: só a inicial de cada palavra (números e símbolos são descartados)
    """
    if valor is None:
        return ""
    texto = str(valor).strip()
    if not texto:
        return ""
    if _RE_EMAIL.match(texto):
        return _mascarar_email(texto)
    if _RE_TELEFONE.match(texto):
        digitos = re.sub(r"\D", "", texto)
        if len(digitos) >= _MIN_DIGITOS_TELEFONE:
            return _mascarar_telefone(digitos)
    return _mascarar_texto(texto)


# Padrões usados pelo filtro de log para achar PII no meio de uma frase.
RE_EMAIL_EM_TEXTO = re.compile(
    r"[^@\s:;,<>()\"']+@[^@\s:;,<>()\"']+\.[A-Za-z]{2,}(?:\.[A-Za-z]{2,})?"
)
RE_TELEFONE_EM_TEXTO = re.compile(r"\+?\(?\d[\d\s()-]{6,}\d")


def mascarar_em_texto(texto: str) -> str:
    """Mascara e-mails e telefones encontrados dentro de um texto maior."""
    texto = RE_EMAIL_EM_TEXTO.sub(lambda m: _mascarar_email(m.group(0)), texto)

    def _tel(m: re.Match) -> str:
        digitos = re.sub(r"\D", "", m.group(0))
        if len(digitos) < _MIN_DIGITOS_TELEFONE:
            return m.group(0)
        return _mascarar_telefone(digitos)

    return RE_TELEFONE_EM_TEXTO.sub(_tel, texto)
