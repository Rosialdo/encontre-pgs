"""Validadores de senha [SEC-01, SEC-02, SEC-03].

Sem regras de composição e sem expiração. O mínimo depende do MFA:
15 quando a senha é o único fator, 8 quando combinada com MFA.
"""

from django.core.exceptions import ValidationError
from django.utils.translation import ngettext

MINIMO_SEM_MFA = 15
MINIMO_COM_MFA = 8
MAXIMO = 128  # NIST pede aceitar ≥ 64; o teto evita abuso do Argon2.


def minimo_para(usuario) -> int:
    """15 se a senha for o único fator; 8 se houver (ou for obrigatório) MFA."""
    if usuario is None:
        return MINIMO_SEM_MFA
    if getattr(usuario, "mfa_obrigatorio", False) or getattr(usuario, "mfa_ativo", False):
        return MINIMO_COM_MFA
    return MINIMO_SEM_MFA


class ComprimentoConformeMFAValidator:
    def validate(self, password, user=None):
        minimo = minimo_para(user)
        if len(password) < minimo:
            raise ValidationError(
                ngettext(
                    "A senha precisa ter pelo menos %(minimo)d caractere.",
                    "A senha precisa ter pelo menos %(minimo)d caracteres.",
                    minimo,
                ),
                code="password_too_short",
                params={"minimo": minimo},
            )
        if len(password) > MAXIMO:
            raise ValidationError(
                "A senha pode ter no máximo %(maximo)d caracteres.",
                code="password_too_long",
                params={"maximo": MAXIMO},
            )

    def get_help_text(self):
        return (
            f"Use pelo menos {MINIMO_SEM_MFA} caracteres ({MINIMO_COM_MFA} se usar "
            "verificação em duas etapas). Espaços e acentos são permitidos; não há "
            "exigência de maiúsculas ou símbolos. Uma frase longa é uma boa senha."
        )


class SenhaComumValidator:
    """``CommonPasswordValidator`` com a lista ampliada e mensagem em pt-BR."""

    def __init__(self, password_list_path=None):
        from django.contrib.auth.password_validation import CommonPasswordValidator

        self._interno = (
            CommonPasswordValidator(password_list_path)
            if password_list_path
            else CommonPasswordValidator()
        )

    def validate(self, password, user=None):
        try:
            self._interno.validate(password, user)
        except ValidationError as erro:
            raise ValidationError(
                "Esta senha aparece em listas de senhas vazadas ou comuns. Escolha outra.",
                code="password_too_common",
            ) from erro

    def get_help_text(self):
        return "A senha não pode estar em listas de senhas vazadas ou comuns."
