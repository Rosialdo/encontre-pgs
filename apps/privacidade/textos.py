"""Textos legais versionados [RF-21, LGPD-03].

Cada versão é um arquivo em ``textos/<tipo>/<versao>.txt`` e nunca é editada
depois de publicada: mudar o texto = criar arquivo novo e subir a versão em
``settings`` (TERMOS_VERSAO, CONSENTIMENTO_VERSAO). Assim a versão gravada no
usuário sempre aponta para o texto exato que ele aceitou.
"""

from dataclasses import dataclass
from functools import cache
from pathlib import Path

from django.conf import settings

PASTA = Path(__file__).resolve().parent / "textos"
TIPOS = {"termos": "TERMOS_VERSAO", "consentimento": "CONSENTIMENTO_VERSAO"}


@dataclass(frozen=True)
class TextoLegal:
    tipo: str
    versao: str
    titulo: str
    paragrafos: tuple[str, ...]


@cache
def _carregar(tipo: str, versao: str) -> TextoLegal:
    if tipo not in TIPOS or "/" in versao or "\\" in versao or versao.startswith("."):
        raise ValueError(f"Texto legal inválido: {tipo} {versao}")
    bruto = (PASTA / tipo / f"{versao}.txt").read_text(encoding="utf-8").strip()
    titulo, _, corpo = bruto.partition("\n")
    paragrafos = tuple(p.strip().replace("\n", " ") for p in corpo.split("\n\n") if p.strip())
    return TextoLegal(tipo, versao, titulo.strip(), paragrafos)


def versao_vigente(tipo: str) -> str:
    return getattr(settings, TIPOS[tipo])


def texto_vigente(tipo: str) -> TextoLegal:
    return _carregar(tipo, versao_vigente(tipo))
