"""Auditoria somente inserção, IP truncado e detalhes sem PII [SEC-32, SEC-33, LGPD-13]."""

from datetime import timedelta

import pytest
from django.contrib.auth.models import AnonymousUser
from django.db import DatabaseError, connection, transaction
from django.test import RequestFactory, override_settings
from django.utils import timezone

from apps.auditoria.models import AuditoriaSomenteInsercao, RegistroAuditoria
from apps.auditoria.servicos import DetalhesComPII, registrar
from tests.apoio.auditoria import registro_antigo

pytestmark = pytest.mark.django_db


def _request(ip="200.129.45.201"):
    return RequestFactory().get("/", REMOTE_ADDR=ip)


def test_registro_nao_pode_ser_alterado_pelo_modelo(lider):
    registro = registrar(lider, "teste", lider, {"x": 1})
    registro.acao = "outra"
    with pytest.raises(AuditoriaSomenteInsercao):
        registro.save()
    with pytest.raises(AuditoriaSomenteInsercao):
        registro.delete()


def test_queryset_nao_altera_nem_apaga(lider):
    registrar(lider, "teste")
    with pytest.raises(AuditoriaSomenteInsercao):
        RegistroAuditoria.objects.update(acao="outra")
    with pytest.raises(AuditoriaSomenteInsercao):
        RegistroAuditoria.objects.all().delete()


def test_trigger_do_banco_recusa_update(lider):
    registro = registrar(lider, "teste")
    with pytest.raises(DatabaseError), transaction.atomic(), connection.cursor() as cursor:
        cursor.execute(
            "UPDATE auditoria_registroauditoria SET acao = %s WHERE id = %s",
            ["adulterada", registro.pk],
        )
    registro.refresh_from_db()
    assert registro.acao == "teste"


def test_retencao_apaga_so_os_antigos(lider):
    registro_antigo(dias=200)
    novo = registrar(lider, "novo")
    apagados = RegistroAuditoria.objects.apagar_anteriores_a(timezone.now() - timedelta(days=183))
    assert apagados == 1
    assert list(RegistroAuditoria.objects.values_list("pk", flat=True)) == [novo.pk]


def test_ip_gravado_truncado(lider):
    registro = registrar(lider, "teste", request=_request("200.129.45.201"))
    assert registro.ip_truncado == "200.129.45.0/24"
    registro6 = registrar(lider, "teste", request=_request("2804:14c:5b83:8000::1"))
    assert registro6.ip_truncado == "2804:14c:5b83::/48"


@override_settings(NUM_PROXIES=1)
def test_ip_vem_do_proxy_confiavel(lider):
    request = RequestFactory().get(
        "/", REMOTE_ADDR="172.18.0.5", HTTP_X_FORWARDED_FOR="200.129.45.201"
    )
    assert registrar(lider, "teste", request=request).ip_truncado == "200.129.45.0/24"


@pytest.mark.parametrize(
    "detalhes",
    [
        {"email": "x"},
        {"telefone": "95999990000"},
        {"nome": "Fulano"},
        {"token": "abc"},
        {"aninhado": {"senha": "x"}},
        {"motivo": "contato: fulano@exemplo.org"},
        {"lista": ["ok", "beltrano@exemplo.org"]},
    ],
)
def test_detalhes_com_pii_sao_recusados(lider, detalhes):
    with pytest.raises(DetalhesComPII):
        registrar(lider, "teste", detalhes=detalhes)
    assert not RegistroAuditoria.objects.exists()


def test_ator_anonimo_vira_sistema():
    registro = registrar(AnonymousUser(), "teste")
    assert registro.ator is None
    assert registrar(None, "teste").ator is None


def test_objeto_guarda_so_tipo_e_id(lider):
    registro = registrar(lider, "teste", lider)
    assert registro.objeto_tipo == "contas.usuario"
    assert registro.objeto_id == str(lider.pk)
