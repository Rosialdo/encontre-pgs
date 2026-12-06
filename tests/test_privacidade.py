"""Textos legais versionados [RF-21, LGPD-03]."""

import pytest
from django.conf import settings

from apps.privacidade.textos import PASTA, texto_vigente

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("tipo", "ajuste"), [("termos", "TERMOS_VERSAO"), ("consentimento", "CONSENTIMENTO_VERSAO")]
)
def test_versao_vigente_tem_arquivo_proprio(tipo, ajuste):
    versao = getattr(settings, ajuste)
    assert versao == "0.1-provisorio"
    assert (PASTA / tipo / f"{versao}.txt").is_file()
    texto = texto_vigente(tipo)
    assert texto.versao == versao
    assert texto.titulo
    assert texto.paragrafos


def test_pagina_de_termos_mostra_versao(client):
    resposta = client.get("/termos/")
    assert resposta.status_code == 200
    assert "Versão 0.1-provisorio" in resposta.content.decode()


def test_consentimento_menciona_dado_sensivel_e_revogacao():
    corpo = " ".join(texto_vigente("consentimento").paragrafos)
    assert "sensível" in corpo
    assert "desativando a minha conta" in corpo


def test_versao_invalida_e_recusada():
    from apps.privacidade.textos import _carregar

    with pytest.raises(ValueError):
        _carregar("termos", "../segredo")
