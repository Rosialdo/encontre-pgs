"""Login, MFA e sessão [RF-22, RF-24, SEC-05, SEC-07, SEC-08]."""

import re
import uuid
from datetime import timedelta

import pytest
from django.conf import settings
from django.contrib.sessions.models import Session
from django.test import Client
from django.urls import URLPattern, URLResolver, get_resolver
from django.utils import timezone

from apps.auditoria.models import RegistroAuditoria
from apps.contas.models import (
    CodigoRecuperacao,
    DispositivoRecuperacao,
    DispositivoTOTP,
    Papel,
    Usuario,
)
from tests.conftest import entrar
from tests.factories import (
    SENHA_PADRAO,
    AdminIgrejaFactory,
    LiderFactory,
    ativar_mfa,
    codigo_atual,
    criar_convite,
)

pytestmark = pytest.mark.django_db

ATIVAR = "/painel/seguranca/mfa/ativar/"


def _login(client, email, senha=SENHA_PADRAO):
    return client.post("/entrar/", {"username": email, "password": senha})


def _sem_csrf(html: bytes) -> str:
    return re.sub(r'name="csrfmiddlewaretoken" value="[^"]+"', "", html.decode())


def _rotas_protegidas():
    def percorrer(padroes, prefixo=""):
        for padrao in padroes:
            rota = prefixo + str(padrao.pattern)
            if isinstance(padrao, URLResolver):
                yield from percorrer(padrao.url_patterns, rota)
            elif isinstance(padrao, URLPattern):
                yield rota

    for rota in percorrer(get_resolver().url_patterns):
        if rota.startswith(("painel/", settings.ADMIN_URL)) and "(?P<" not in rota:
            yield "/" + re.sub(r"<uuid:\w+>", str(uuid.uuid4()), rota).replace("<str:", "<")


# --- Login [RF-22, SEC-08] -----------------------------------------------------


def test_login_por_email_e_senha(client, lider):
    resposta = _login(client, lider.email.upper())
    assert resposta.status_code == 302
    assert resposta["Location"] == "/painel/"
    assert client.get("/painel/").status_code == 200
    assert RegistroAuditoria.objects.filter(acao="login", ator=lider).exists()


def test_mesma_mensagem_para_email_inexistente_senha_errada_e_conta_inativa(lider):
    inativo = LiderFactory(igreja=lider.igreja, is_active=False)
    respostas = [
        _login(Client(), "ninguem@exemplo.org"),
        _login(Client(), lider.email, "senha errada mas bem comprida"),
        _login(Client(), inativo.email),
    ]
    assert {r.status_code for r in respostas} == {200}
    paginas = {
        _sem_csrf(r.content)
        .replace(inativo.email, "")
        .replace(lider.email, "")
        .replace("ninguem@exemplo.org", "")
        for r in respostas
    }
    assert len(paginas) == 1
    assert "E-mail ou senha incorretos." in paginas.pop()


def test_falha_de_login_auditada_sem_email(client, lider):
    _login(client, lider.email, "senha errada mas bem comprida")
    registro = RegistroAuditoria.objects.get(acao="login_falha")
    assert registro.ator is None
    assert lider.email not in str(registro.detalhes)


def test_logout_so_por_post(client, lider):
    entrar(client, lider)
    assert client.get("/sair/").status_code == 405
    client.post("/sair/")
    assert client.get("/painel/").status_code == 302


# --- MFA obrigatório [RF-22, SEC-05] -----------------------------------------------


@pytest.mark.parametrize("papel", [Papel.ADMIN_IGREJA, Papel.COORDENACAO])
def test_admin_sem_mfa_nao_acessa_nada_do_painel(client, igreja, papel):
    usuario = AdminIgrejaFactory(
        papel=papel, igreja=igreja if papel == Papel.ADMIN_IGREJA else None
    )
    entrar(client, usuario)
    rotas = list(_rotas_protegidas())
    assert len(rotas) > 10
    for rota in rotas:
        resposta = client.get(rota)
        if rota == ATIVAR:
            assert resposta.status_code == 200
        else:
            assert resposta.status_code == 302, rota
            assert resposta["Location"] == ATIVAR, rota
        resposta = client.post(rota, {})
        if rota != ATIVAR:
            assert resposta.status_code == 302, rota
            assert resposta["Location"] == ATIVAR, rota


def test_admin_com_senha_de_8_nao_acessa_painel_antes_do_mfa(client, igreja):
    _, token = criar_convite(Papel.ADMIN_IGREJA, igreja, email="admin8@exemplo.org")
    client.get(f"/convite/{token}/")
    client.post(
        "/convite/aceitar/",
        {
            "nome": "Admin Fictício",
            "senha1": "trilho7q",
            "senha2": "trilho7q",
            "aceito_termos": "on",
            "consentimento": "on",
        },
    )
    admin = Usuario.objects.get(email="admin8@exemplo.org")
    assert admin.check_password("trilho7q")
    for rota in _rotas_protegidas():
        if rota != ATIVAR:
            resposta = client.get(rota)
            assert (resposta.status_code, resposta["Location"]) == (302, ATIVAR), rota


def test_com_mfa_o_login_pede_o_codigo(client, lider):
    dispositivo = ativar_mfa(lider)
    _login(client, lider.email)
    resposta = client.get("/painel/")
    assert resposta.status_code == 302
    assert resposta["Location"].startswith("/entrar/verificacao/?next=")
    assert client.get("/painel/seguranca/").status_code == 302
    resposta = client.post(
        "/entrar/verificacao/", {"codigo": codigo_atual(dispositivo), "next": "/painel/"}
    )
    assert resposta.status_code == 302
    assert client.get("/painel/").status_code == 200
    assert RegistroAuditoria.objects.filter(acao="mfa_verificado", ator=lider).exists()


def test_codigo_errado_nao_libera(client, lider):
    dispositivo = ativar_mfa(lider)
    _login(client, lider.email)
    errado = f"{(int(codigo_atual(dispositivo)) + 1) % 1_000_000:06d}"
    client.post("/entrar/verificacao/", {"codigo": errado})
    assert client.get("/painel/").status_code == 302
    assert RegistroAuditoria.objects.filter(acao="mfa_falha").exists()


def test_codigo_totp_reutilizado_e_recusado(lider):
    dispositivo = ativar_mfa(lider)
    codigo = codigo_atual(dispositivo)
    assert dispositivo.verify_token(codigo)
    assert not DispositivoTOTP.objects.get(pk=dispositivo.pk).verify_token(codigo)


def test_tolerancia_de_um_intervalo(lider):
    dispositivo = ativar_mfa(lider)
    assert dispositivo.verify_token(codigo_atual(dispositivo, -1))
    assert dispositivo.verify_token(codigo_atual(dispositivo, +1))


def test_fora_da_tolerancia_e_recusado(lider):
    dispositivo = ativar_mfa(lider)
    assert not dispositivo.verify_token(codigo_atual(dispositivo, -2))


def test_codigo_mais_antigo_que_o_ultimo_aceito_e_recusado(lider):
    dispositivo = ativar_mfa(lider)
    assert dispositivo.verify_token(codigo_atual(dispositivo, +1))
    dispositivo.throttle_reset()
    assert not dispositivo.verify_token(codigo_atual(dispositivo, 0))


def test_tentativas_erradas_sao_freadas(lider):
    dispositivo = ativar_mfa(lider)
    assert not dispositivo.verify_token(
        "000000" if codigo_atual(dispositivo) != "000000" else "111111"
    )
    # Logo após um erro, nem o código certo passa (espera exponencial).
    assert not dispositivo.verify_token(codigo_atual(dispositivo))


def test_segredo_totp_nunca_em_claro_no_banco(lider):
    import base64

    from django.db import connection

    dispositivo = ativar_mfa(lider)
    segredo_hex = dispositivo.segredo
    segredo_b32 = base64.b32encode(bytes.fromhex(segredo_hex)).decode().rstrip("=")
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM contas_dispositivototp WHERE id = %s", [dispositivo.pk])
        linha = cursor.fetchone()
    bruto = b"".join(
        bytes(v) if isinstance(v, memoryview | bytes) else str(v).encode() for v in linha
    )
    assert segredo_hex.encode() not in bruto
    assert segredo_b32.encode() not in bruto
    assert bytes.fromhex(segredo_hex) not in bruto


def test_codigos_de_recuperacao_hash_e_uso_unico(lider):
    ativar_mfa(lider)
    recuperacao = DispositivoRecuperacao.objects.get(user=lider)
    codigos = recuperacao.gerar_codigos()
    assert len(codigos) == 10
    assert len(set(codigos)) == 10
    hashes = set(CodigoRecuperacao.objects.values_list("codigo_hash", flat=True))
    assert all(len(h) == 64 for h in hashes)
    assert not any(c.replace("-", "") in h or c in h for c in codigos for h in hashes)
    assert recuperacao.verify_token(codigos[0].lower())
    recuperacao.throttle_reset()
    assert not recuperacao.verify_token(codigos[0])
    recuperacao.throttle_reset()
    assert recuperacao.verify_token(codigos[1])
    assert recuperacao.restantes() == 8


def test_novos_codigos_invalidam_os_antigos(lider):
    ativar_mfa(lider)
    recuperacao = DispositivoRecuperacao.objects.get(user=lider)
    antigos = recuperacao.gerar_codigos()
    recuperacao.gerar_codigos()
    assert not recuperacao.verify_token(antigos[0])


def test_login_com_codigo_de_recuperacao(client, lider):
    ativar_mfa(lider)
    codigos = DispositivoRecuperacao.objects.get(user=lider).gerar_codigos()
    _login(client, lider.email)
    client.post("/entrar/verificacao/", {"codigo": codigos[0]})
    assert client.get("/painel/").status_code == 200
    registro = RegistroAuditoria.objects.get(acao="codigo_recuperacao_usado")
    assert registro.detalhes == {"restantes": 9}


def test_lider_ativa_mfa_e_recebe_codigos(client, lider):
    entrar(client, lider)
    pagina = client.get(ATIVAR)
    html = pagina.content.decode()
    assert "no-store" in pagina["Cache-Control"]
    assert 'src="data:image/svg+xml;base64,' in html
    dispositivo = DispositivoTOTP.objects.get(user=lider)
    assert not dispositivo.confirmed
    resposta = client.post(ATIVAR, {"codigo": codigo_atual(dispositivo)})
    assert resposta.status_code == 200
    assert "no-store" in resposta["Cache-Control"]
    assert (
        len(re.findall(r"<li>[A-Z2-9]{4}-[A-Z2-9]{4}-[A-Z2-9]{4}</li>", resposta.content.decode()))
        == 10
    )
    lider.refresh_from_db()
    assert lider.mfa_ativo
    assert client.get("/painel/").status_code == 200  # sessão já verificada
    assert RegistroAuditoria.objects.filter(acao="mfa_ativado", ator=lider).exists()


# --- Desativar MFA exige senha de 15+ [SEC-01] --------------------------------------


def _lider_com_mfa_e_senha(client, igreja, senha):
    lider = LiderFactory(igreja=igreja, password=senha)
    dispositivo = ativar_mfa(lider)
    entrar(client, lider)
    return lider, dispositivo


def test_lider_com_senha_curta_precisa_definir_senha_longa(client, igreja):
    lider, dispositivo = _lider_com_mfa_e_senha(client, igreja, "trilho7qx")
    client.post(
        "/painel/seguranca/mfa/desativar/",
        {"senha_atual": "trilho7qx", "codigo": codigo_atual(dispositivo)},
    )
    assert lider.mfa_ativo
    nova = "uma nova frase bem comprida"
    client.post(
        "/painel/seguranca/mfa/desativar/",
        {
            "senha_atual": "trilho7qx",
            "codigo": codigo_atual(dispositivo),
            "senha1": nova,
            "senha2": nova,
        },
    )
    lider.refresh_from_db()
    assert not lider.mfa_ativo
    assert lider.check_password(nova)
    assert RegistroAuditoria.objects.filter(acao="mfa_desativado", ator=lider).exists()
    assert client.get("/painel/").status_code == 200  # continua logado


def test_lider_com_senha_longa_desativa_direto(client, igreja):
    lider, dispositivo = _lider_com_mfa_e_senha(client, igreja, SENHA_PADRAO)
    client.post(
        "/painel/seguranca/mfa/desativar/",
        {"senha_atual": SENHA_PADRAO, "codigo": codigo_atual(dispositivo)},
    )
    assert not lider.mfa_ativo
    assert not DispositivoRecuperacao.objects.filter(user=lider).exists()


def test_senha_errada_nao_consome_o_codigo(client, igreja):
    lider, dispositivo = _lider_com_mfa_e_senha(client, igreja, SENHA_PADRAO)
    codigo = codigo_atual(dispositivo)
    client.post("/painel/seguranca/mfa/desativar/", {"senha_atual": "errada", "codigo": codigo})
    assert lider.mfa_ativo
    assert DispositivoTOTP.objects.get(pk=dispositivo.pk).verify_token(codigo)


def test_admin_nao_pode_desativar_mfa(client, admin_igreja):
    dispositivo = DispositivoTOTP.objects.get(user=admin_igreja)
    entrar(client, admin_igreja)
    client.post(
        "/painel/seguranca/mfa/desativar/",
        {"senha_atual": SENHA_PADRAO, "codigo": codigo_atual(dispositivo)},
    )
    assert admin_igreja.mfa_ativo


# --- Sessão [SEC-07, RF-24] -------------------------------------------------------


def test_chave_de_sessao_muda_no_login_e_apos_o_mfa(client, lider):
    dispositivo = ativar_mfa(lider)
    client.get("/entrar/")
    client.session.save()
    chave_anonima = client.session.session_key
    _login(client, lider.email)
    chave_login = client.session.session_key
    assert chave_login != chave_anonima
    client.post("/entrar/verificacao/", {"codigo": codigo_atual(dispositivo)})
    assert client.session.session_key != chave_login


@pytest.mark.parametrize(
    ("fixture", "segundos"),
    [("admin_igreja", 30 * 60), ("coordenacao", 30 * 60), ("lider", 12 * 60 * 60)],
)
def test_inatividade_por_papel(client, request, fixture, segundos):
    usuario = request.getfixturevalue(fixture)
    entrar(client, usuario)
    client.get("/painel/")
    assert client.session.get_expiry_age() == segundos


def test_sessao_expirada_volta_ao_login(client, admin_igreja):
    entrar(client, admin_igreja)
    client.get("/painel/")
    Session.objects.filter(session_key=client.session.session_key).update(
        expire_date=timezone.now() - timedelta(seconds=1)
    )
    resposta = client.get("/painel/")
    assert resposta.status_code == 302
    assert resposta["Location"].startswith("/entrar/")


def test_encerrar_as_outras_sessoes(lider):
    atual, outra = Client(), Client()
    entrar(atual, lider)
    entrar(outra, lider)
    atual.post("/painel/seguranca/sessoes/encerrar/")
    assert atual.get("/painel/").status_code == 200
    assert outra.get("/painel/").status_code == 302
    assert RegistroAuditoria.objects.filter(acao="sessoes_encerradas", ator=lider).exists()


def test_trocar_senha_encerra_as_outras_sessoes(lider):
    atual, outra = Client(), Client()
    entrar(atual, lider)
    entrar(outra, lider)
    nova = "outra frase longa para a conta"
    atual.post(
        "/painel/seguranca/senha/",
        {"senha_atual": SENHA_PADRAO, "senha1": nova, "senha2": nova},
    )
    lider.refresh_from_db()
    assert lider.check_password(nova)
    assert atual.get("/painel/").status_code == 200
    assert outra.get("/painel/").status_code == 302


def test_ultimos_acessos_so_do_proprio_usuario_com_ip_truncado(client, lider):
    outro = LiderFactory(igreja=lider.igreja)
    _login(Client(REMOTE_ADDR="200.129.45.201"), lider.email)
    _login(Client(REMOTE_ADDR="187.10.20.30"), outro.email)
    entrar(client, lider)
    html = client.get("/painel/seguranca/").content.decode()
    assert "200.129.45.0/24" in html
    assert "200.129.45.201" not in html
    assert "187.10.20.0/24" not in html
