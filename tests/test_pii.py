"""Mascaramento de PII para logs [LGPD-13, CLAUDE §5.6]."""

import pytest

from apps.core.pii import mascarar


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("joao.silva@gmail.com", "j***@g***.com"),
        ("Maria@Exemplo.com.br", "M***@E***.com.br"),
        ("a@b.io", "a***@b***.io"),
    ],
)
def test_mascarar_email(valor, esperado):
    assert mascarar(valor) == esperado


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("(95) 99123-4567", "*********67"),
        ("+55 95 99123-4567", "***********67"),
        ("95991234567", "*********67"),
    ],
)
def test_mascarar_telefone(valor, esperado):
    resultado = mascarar(valor)
    assert resultado == esperado
    assert "9912" not in resultado


def test_mascarar_texto():
    assert mascarar("Maria da Silva") == "M*** d*** S***"
    mensagem = "Moro na Rua das Flores, 123, quero participar"
    resultado = mascarar(mensagem)
    assert "Flores" not in resultado
    assert "123" not in resultado


@pytest.mark.parametrize("valor", [None, "", "   "])
def test_mascarar_vazio_e_malformado(valor):
    assert mascarar(valor) == ""


def test_mascarar_email_malformado_nao_vaza():
    resultado = mascarar("joao@")
    assert "joao" not in resultado
