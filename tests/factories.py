"""Fábricas com dados FICTÍCIOS (Faker pt_BR) [CLAUDE §5.12]."""

import factory
from django.utils import timezone

from apps.contas.models import Convite, DispositivoRecuperacao, DispositivoTOTP, Papel, Usuario
from apps.core.tokens import gerar_token
from apps.igrejas.models import Igreja

SENHA_PADRAO = "uma frase longa e fictícia para testes"


class IgrejaFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Igreja

    nome = factory.Sequence(lambda n: f"Igreja Fictícia {n}")
    slug = factory.Sequence(lambda n: f"igreja-ficticia-{n}")
    ativa = True


class UsuarioFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Usuario
        skip_postgeneration_save = True

    nome = factory.Faker("name", locale="pt_BR")
    email = factory.Sequence(lambda n: f"pessoa{n}@exemplo.org")
    papel = Papel.LIDER
    igreja = factory.SubFactory(IgrejaFactory)
    termos_versao = "0.1-provisorio"
    consentimento_versao = "0.1-provisorio"

    @factory.post_generation
    def password(obj, create, extracted, **kwargs):
        obj.set_password(extracted or SENHA_PADRAO)
        if create:
            obj.save(update_fields=["password"])


class LiderFactory(UsuarioFactory):
    papel = Papel.LIDER


class AdminIgrejaFactory(UsuarioFactory):
    papel = Papel.ADMIN_IGREJA


class CoordenacaoFactory(UsuarioFactory):
    papel = Papel.COORDENACAO
    igreja = None
    is_superuser = True


def ativar_mfa(usuario) -> DispositivoTOTP:
    dispositivo = DispositivoTOTP.objects.create(
        user=usuario,
        name="Aplicativo autenticador",
        confirmed=True,
        segredo=DispositivoTOTP.gerar_segredo(),
    )
    DispositivoRecuperacao.objects.create(
        user=usuario, name="Códigos de recuperação", confirmed=True
    )
    return dispositivo


def codigo_atual(dispositivo: DispositivoTOTP, deslocamento: int = 0) -> str:
    return dispositivo.codigo_para(dispositivo._intervalo_atual() + deslocamento)


def criar_convite(papel=Papel.LIDER, igreja=None, email=None, **campos) -> tuple[Convite, str]:
    token, token_hash = gerar_token()
    agora = timezone.now()
    if papel != Papel.COORDENACAO and igreja is None:
        igreja = IgrejaFactory()
    convite = Convite.objects.create(
        email=email or f"convidado-{token_hash[:8]}@exemplo.org",
        papel=papel,
        igreja=igreja,
        token_hash=token_hash,
        criado_em=agora,
        expira_em=campos.pop("expira_em", agora + Convite.VALIDADE),
        **campos,
    )
    return convite, token
