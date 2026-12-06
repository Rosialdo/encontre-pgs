"""Cadastro só por convite, aceite, reenvio/revogação e escopo [RF-20, RF-21, RF-25, RN-12,
SEC-09, SEC-10, SEC-11]."""

import hashlib
import re
from datetime import timedelta

import pytest
from django.core import mail
from django.urls import URLPattern, URLResolver, get_resolver
from django.utils import timezone

from apps.auditoria.models import RegistroAuditoria
from apps.contas import servicos
from apps.contas.models import Convite, Papel, Usuario
from tests.factories import SENHA_PADRAO, IgrejaFactory, criar_convite

pytestmark = pytest.mark.django_db


def _dados_aceite(**extra):
    return {
        "nome": "Pessoa Fictícia",
        "telefone": "",
        "senha1": SENHA_PADRAO,
        "senha2": SENHA_PADRAO,
        "aceito_termos": "on",
        "consentimento": "on",
        **extra,
    }


def _abrir(client, token):
    return client.get(f"/convite/{token}/")


def _aceitar(client, token, **extra):
    _abrir(client, token)
    return client.post("/convite/aceitar/", _dados_aceite(**extra))


# --- Só por convite ---------------------------------------------------------


def test_sem_convite_nenhum_caminho_cria_usuario(client):
    antes = Usuario.objects.count()
    assert "Convite inválido" in client.get("/convite/aceitar/").content.decode()
    client.post("/convite/aceitar/", _dados_aceite())
    client.post("/convite/token-inventado/", _dados_aceite())
    _aceitar(client, "token-inventado")
    assert Usuario.objects.count() == antes


def test_token_tem_256_bits_e_so_o_hash_vai_ao_banco(admin_igreja):
    convite, token = servicos.criar_convite(
        admin_igreja, "novo@exemplo.org", Papel.LIDER, admin_igreja.igreja
    )
    assert len(token) >= 43
    assert convite.token_hash == hashlib.sha256(token.encode()).hexdigest()
    linha = Convite.objects.filter(pk=convite.pk).values().get()
    assert all(token not in str(valor) for valor in linha.values())


def test_aceite_completo_cria_conta_do_convite(client, igreja):
    convite, token = criar_convite(Papel.LIDER, igreja, email="novo.lider@exemplo.org")
    resposta = _abrir(client, token)
    assert resposta.status_code == 302
    assert resposta["Location"] == "/convite/aceitar/"
    assert token not in resposta["Location"]
    assert resposta["Referrer-Policy"] == "no-referrer"
    formulario = client.get("/convite/aceitar/")
    assert formulario["Referrer-Policy"] == "no-referrer"
    assert "no-store" in formulario["Cache-Control"]

    resposta = client.post("/convite/aceitar/", _dados_aceite(telefone="(95) 99999-0000"))
    assert resposta.status_code == 302
    usuario = Usuario.objects.get(email="novo.lider@exemplo.org")
    assert (usuario.papel, usuario.igreja) == (Papel.LIDER, igreja)
    assert usuario.password.startswith("argon2$argon2id$")
    assert usuario.termos_versao == "0.1-provisorio"
    assert usuario.consentimento_versao == "0.1-provisorio"
    assert usuario.termos_aceitos_em and usuario.consentimento_em
    convite.refresh_from_db()
    assert convite.usado_em is not None
    assert client.get("/painel/").status_code == 200
    assert RegistroAuditoria.objects.filter(acao="conta_criada", ator=usuario).exists()


def test_post_nao_muda_email_papel_nem_igreja(client, igreja):
    _, token = criar_convite(Papel.LIDER, igreja, email="lider@exemplo.org")
    outra = IgrejaFactory()
    _aceitar(
        client,
        token,
        email="intruso@exemplo.org",
        papel=Papel.COORDENACAO,
        igreja=str(outra.pk),
        is_superuser="on",
    )
    usuario = Usuario.objects.get()
    assert usuario.email == "lider@exemplo.org"
    assert usuario.papel == Papel.LIDER
    assert usuario.igreja == igreja
    assert not usuario.is_superuser
    assert not Usuario.objects.filter(email="intruso@exemplo.org").exists()


def test_convite_so_pode_ser_usado_uma_vez(client, igreja):
    from django.test import Client

    _, token = criar_convite(Papel.LIDER, igreja)
    segundo = Client()
    _abrir(segundo, token)  # abriu o link antes do primeiro concluir
    _aceitar(client, token)
    assert Usuario.objects.count() == 1
    resposta = segundo.post("/convite/aceitar/", _dados_aceite(nome="Outra Pessoa"))
    assert "Convite inválido" in resposta.content.decode()
    assert "Convite inválido" in _abrir(Client(), token).content.decode()
    assert Usuario.objects.count() == 1


def test_convite_expira_em_72_horas(admin_igreja):
    antes = timezone.now()
    convite, _ = servicos.criar_convite(
        admin_igreja, "a@exemplo.org", Papel.LIDER, admin_igreja.igreja
    )
    assert timedelta(hours=72) == Convite.VALIDADE
    assert antes + timedelta(hours=72) <= convite.expira_em <= timezone.now() + timedelta(hours=72)


def _sem_csrf(html: bytes) -> str:
    return re.sub(r'name="csrfmiddlewaretoken" value="[^"]+"', "", html.decode())


def test_mensagem_generica_para_qualquer_convite_invalido(client, igreja):
    _, expirado = criar_convite(Papel.LIDER, igreja, expira_em=timezone.now() - timedelta(1))
    _, usado = criar_convite(Papel.LIDER, igreja, usado_em=timezone.now())
    _, revogado = criar_convite(Papel.LIDER, igreja, revogado_em=timezone.now())
    respostas = [_abrir(client, t) for t in ("nao-existe", expirado, usado, revogado)]
    assert {r.status_code for r in respostas} == {200}
    conteudos = {_sem_csrf(r.content) for r in respostas}
    assert len(conteudos) == 1
    assert "Convite inválido ou expirado" in conteudos.pop()


def test_termos_e_consentimento_separados_obrigatorios_e_desmarcados(client, igreja):
    _, token = criar_convite(Papel.LIDER, igreja)
    _abrir(client, token)
    html = client.get("/convite/aceitar/").content.decode()
    for nome in ("aceito_termos", "consentimento"):
        caixa = re.search(rf'<input[^>]*name="{nome}"[^>]*>', html).group(0)
        assert 'type="checkbox"' in caixa
        assert "checked" not in caixa
    assert "Versão 0.1-provisorio" in html
    for faltando in ("aceito_termos", "consentimento"):
        dados = _dados_aceite()
        dados.pop(faltando)
        client.post("/convite/aceitar/", dados)
        assert not Usuario.objects.exists()


def test_um_convite_pendente_por_email(admin_igreja):
    igreja = admin_igreja.igreja
    servicos.criar_convite(admin_igreja, "dup@exemplo.org", Papel.LIDER, igreja)
    with pytest.raises(servicos.ErroConvite):
        servicos.criar_convite(admin_igreja, "DUP@exemplo.org", Papel.LIDER, igreja)


def test_convite_expirado_libera_o_email(admin_igreja):
    igreja = admin_igreja.igreja
    antigo, _ = servicos.criar_convite(admin_igreja, "dup@exemplo.org", Papel.LIDER, igreja)
    Convite.objects.filter(pk=antigo.pk).update(expira_em=timezone.now() - timedelta(hours=1))
    novo, _ = servicos.criar_convite(admin_igreja, "dup@exemplo.org", Papel.LIDER, igreja)
    antigo.refresh_from_db()
    assert antigo.revogado_em is not None
    assert novo.valido()


def test_email_que_ja_tem_conta_nao_recebe_convite(admin_igreja, lider):
    with pytest.raises(servicos.ErroConvite):
        servicos.criar_convite(admin_igreja, lider.email, Papel.LIDER, admin_igreja.igreja)


# --- Painel: reenviar e revogar [RF-25] --------------------------------------


def test_reenviar_gera_token_novo_e_invalida_o_anterior(entrar_como, admin_igreja, client):
    convite, token_antigo = criar_convite(Papel.LIDER, admin_igreja.igreja)
    entrar_como(admin_igreja)
    assert not mail.outbox
    resposta = client.post(f"/painel/convites/{convite.pk}/reenviar/")
    assert resposta.status_code == 302
    assert len(mail.outbox) == 1
    token_novo = re.search(r"/convite/([\w-]+)/", mail.outbox[0].body).group(1)
    assert token_novo != token_antigo
    assert Convite.buscar_valido(token_antigo) is None
    assert Convite.buscar_valido(token_novo) == convite
    assert RegistroAuditoria.objects.filter(acao="convite_reenviado").exists()


def test_convite_revogado_nao_pode_ser_aceito(entrar_como, admin_igreja, client):
    from django.test import Client

    convite, token = criar_convite(Papel.LIDER, admin_igreja.igreja)
    entrar_como(admin_igreja)
    client.post(f"/painel/convites/{convite.pk}/revogar/")
    convite.refresh_from_db()
    assert convite.revogado_em is not None
    _aceitar(Client(), token)
    assert not Usuario.objects.filter(email=convite.email).exists()


# --- Escopo e IDOR [SEC-10] --------------------------------------------------


def test_admin_convida_so_lider_da_propria_igreja(entrar_como, admin_igreja, client):
    outra = IgrejaFactory()
    entrar_como(admin_igreja)
    client.post("/painel/convites/novo/", {"email": "adm@exemplo.org", "papel": "ADMIN_IGREJA"})
    assert not Convite.objects.filter(email="adm@exemplo.org").exists()
    client.post(
        "/painel/convites/novo/",
        {"email": "lider@exemplo.org", "papel": "LIDER", "igreja": str(outra.pk)},
    )
    convite = Convite.objects.get(email="lider@exemplo.org")
    assert convite.igreja == admin_igreja.igreja
    assert convite.criado_por == admin_igreja


def test_coordenacao_convida_admin_de_qualquer_igreja(entrar_como, coordenacao, client, igreja):
    entrar_como(coordenacao)
    resposta = client.post(
        "/painel/convites/novo/",
        {"email": "adm@exemplo.org", "papel": "ADMIN_IGREJA", "igreja": str(igreja.pk)},
    )
    assert resposta.status_code == 302
    convite = Convite.objects.get(email="adm@exemplo.org")
    assert (convite.papel, convite.igreja) == (Papel.ADMIN_IGREJA, igreja)
    client.post("/painel/convites/novo/", {"email": "c@exemplo.org", "papel": "COORDENACAO"})
    assert not Convite.objects.filter(email="c@exemplo.org").exists()


def test_idor_convite_de_outra_igreja_da_404(entrar_como, admin_igreja, client):
    convite, _ = criar_convite(Papel.LIDER, IgrejaFactory())
    entrar_como(admin_igreja)
    assert client.post(f"/painel/convites/{convite.pk}/reenviar/").status_code == 404
    assert client.post(f"/painel/convites/{convite.pk}/revogar/").status_code == 404
    convite.refresh_from_db()
    assert convite.revogado_em is None
    assert convite.email not in client.get("/painel/convites/").content.decode()


def test_admin_nao_ve_convite_de_admin_da_propria_igreja(entrar_como, admin_igreja, client):
    convite, _ = criar_convite(Papel.ADMIN_IGREJA, admin_igreja.igreja)
    entrar_como(admin_igreja)
    assert client.post(f"/painel/convites/{convite.pk}/revogar/").status_code == 404


def test_lider_nao_acessa_convites(entrar_como, lider, client):
    convite, _ = criar_convite(Papel.LIDER, lider.igreja)
    entrar_como(lider)
    assert client.get("/painel/convites/").status_code == 404
    assert client.get("/painel/convites/novo/").status_code == 404
    assert client.post(f"/painel/convites/{convite.pk}/revogar/").status_code == 404


def test_anonimo_vai_para_o_login(client):
    resposta = client.get("/painel/convites/")
    assert resposta.status_code == 302
    assert resposta["Location"].startswith("/entrar/")


def test_email_de_convite_so_tem_link_papel_e_igreja(entrar_como, admin_igreja, client):
    entrar_como(admin_igreja)
    client.post("/painel/convites/novo/", {"email": "lider@exemplo.org", "papel": "LIDER"})
    assert len(mail.outbox) == 1
    corpo = mail.outbox[0].body
    assert "/convite/" in corpo
    assert admin_igreja.igreja.nome in corpo
    assert admin_igreja.email not in corpo
    assert admin_igreja.nome not in corpo


def test_auditoria_do_convite_sem_email(admin_igreja):
    servicos.criar_convite(admin_igreja, "segredo@exemplo.org", Papel.LIDER, admin_igreja.igreja)
    registro = RegistroAuditoria.objects.get(acao="convite_criado")
    assert registro.ator == admin_igreja
    assert "segredo@exemplo.org" not in str(registro.detalhes)


def _rotas(padroes, prefixo=""):
    for padrao in padroes:
        rota = prefixo + str(padrao.pattern)
        if isinstance(padrao, URLResolver):
            yield from _rotas(padrao.url_patterns, rota)
        elif isinstance(padrao, URLPattern):
            yield rota


def test_rotas_novas_nao_usam_id_sequencial():
    for rota in _rotas(get_resolver().url_patterns):
        assert "<int:" not in rota, rota
        if rota.startswith("painel/") and "<" in rota:
            assert "<uuid:" in rota, rota
