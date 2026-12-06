"""Campo cifrado em repouso com MultiFernet [SEC-12, CLAUDE §5.3]."""

import pytest
from cryptography.fernet import Fernet
from django.db import connection
from django.test import override_settings

from tests.apoio.models import ModeloCifrado

pytestmark = pytest.mark.django_db

ENDERECO = "Rua das Flores, 123, Bairro Fictício"


def _valor_bruto(pk):
    with connection.cursor() as cursor:
        cursor.execute("SELECT texto FROM apoio_modelocifrado WHERE id = %s", [pk])
        (bruto,) = cursor.fetchone()
    return bytes(bruto)


def test_grava_cifrado_no_banco(settings):
    obj = ModeloCifrado.objects.create(texto=ENDERECO)
    bruto = _valor_bruto(obj.pk)
    assert ENDERECO.encode() not in bruto
    assert b"Flores" not in bruto
    chave = settings.FIELD_ENCRYPTION_KEYS[0]
    assert Fernet(chave.encode()).decrypt(bruto).decode() == ENDERECO


def test_le_em_claro():
    obj = ModeloCifrado.objects.create(texto=ENDERECO)
    assert ModeloCifrado.objects.get(pk=obj.pk).texto == ENDERECO


def test_cifra_nao_deterministica():
    a = ModeloCifrado.objects.create(texto=ENDERECO)
    b = ModeloCifrado.objects.create(texto=ENDERECO)
    assert _valor_bruto(a.pk) != _valor_bruto(b.pk)


def test_funciona_apos_rotacao_de_chave(settings):
    antiga = settings.FIELD_ENCRYPTION_KEYS[0]
    nova = Fernet.generate_key().decode()
    obj = ModeloCifrado.objects.create(texto=ENDERECO)

    # Nova chave primária, antiga ainda aceita para leitura.
    with override_settings(FIELD_ENCRYPTION_KEYS=[nova, antiga]):
        lido = ModeloCifrado.objects.get(pk=obj.pk)
        assert lido.texto == ENDERECO
        lido.save()  # regrava com a chave nova
        assert Fernet(nova.encode()).decrypt(_valor_bruto(obj.pk)).decode() == ENDERECO

    # Chave antiga removida: o registro regravado continua legível.
    with override_settings(FIELD_ENCRYPTION_KEYS=[nova]):
        assert ModeloCifrado.objects.get(pk=obj.pk).texto == ENDERECO


@pytest.mark.parametrize("valor", [None, ""])
def test_nulo_e_vazio(valor):
    obj = ModeloCifrado.objects.create(texto=valor)
    assert ModeloCifrado.objects.get(pk=obj.pk).texto == valor


def test_sem_chave_configurada_falha(settings):
    from django.core.exceptions import ImproperlyConfigured

    settings.FIELD_ENCRYPTION_KEYS = []
    with pytest.raises(ImproperlyConfigured):
        ModeloCifrado.objects.create(texto=ENDERECO)


def test_chave_invalida_falha(settings):
    from django.core.exceptions import ImproperlyConfigured

    settings.FIELD_ENCRYPTION_KEYS = ["nao-e-uma-chave-fernet"]
    with pytest.raises(ImproperlyConfigured):
        ModeloCifrado.objects.create(texto=ENDERECO)


def test_nao_permite_filtrar_pelo_texto():
    from django.core.exceptions import FieldError

    with pytest.raises(FieldError):
        list(ModeloCifrado.objects.filter(texto=ENDERECO))
    assert ModeloCifrado.objects.filter(texto__isnull=True).count() == 0


def test_serializacao_nao_expoe_texto_em_claro():
    from django.core import serializers

    ModeloCifrado.objects.create(texto=ENDERECO)
    dump = serializers.serialize("json", ModeloCifrado.objects.all())
    assert "Flores" not in dump


def test_formulario_usa_campo_de_texto():
    from django import forms

    campo = ModeloCifrado._meta.get_field("texto").formfield()
    assert isinstance(campo, forms.CharField)
    assert isinstance(campo.widget, forms.Textarea)
