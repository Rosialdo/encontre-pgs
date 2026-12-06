"""Contas e acesso [RF-20…26, SEC-01…09].

- ``Usuario``: AUTH_USER_MODEL, login por e-mail, papel e igreja.
- ``Convite``: única forma de criar conta (token só como sha256, 72 h, uso único).
- ``TokenRecuperacaoSenha``: recuperação de senha (sha256, 1 h, uso único).
- ``DispositivoTOTP`` / ``DispositivoRecuperacao``: MFA sobre o django-otp, com o
  segredo cifrado e os códigos de recuperação só como hash.
- ``HistoricoBloqueio``: base do bloqueio progressivo do django-axes.
"""

import hashlib
import hmac
import secrets
import time
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models, transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django_otp.models import Device, ThrottlingMixin
from django_otp.oath import hotp

from apps.core.campos import CampoTextoCifrado
from apps.core.tokens import hash_token


class Papel(models.TextChoices):
    COORDENACAO = "COORDENACAO", "Coordenação"
    ADMIN_IGREJA = "ADMIN_IGREJA", "Admin de Igreja"
    LIDER = "LIDER", "Líder de PG"


# Papéis para os quais o MFA é obrigatório [SEC-05].
PAPEIS_COM_MFA_OBRIGATORIO = frozenset({Papel.COORDENACAO, Papel.ADMIN_IGREJA})


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def _criar(self, email, password, **campos):
        if not email:
            raise ValueError("O e-mail é obrigatório.")
        usuario = self.model(email=self.normalize_email(email).lower(), **campos)
        usuario.set_password(password)
        usuario.full_clean(exclude=["password"])
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, password=None, **campos):
        campos.setdefault("papel", Papel.LIDER)
        campos.setdefault("is_superuser", False)
        return self._criar(email, password, **campos)

    def create_superuser(self, email, password=None, **campos):
        campos["papel"] = Papel.COORDENACAO
        campos["is_superuser"] = True
        campos["igreja"] = None
        return self._criar(email, password, **campos)

    def get_by_natural_key(self, username):
        return self.get(**{self.model.USERNAME_FIELD: (username or "").strip().lower()})


class Usuario(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nome = models.CharField("nome", max_length=150)
    email = models.EmailField("e-mail", unique=True)
    telefone = models.CharField("telefone", max_length=20, blank=True)
    papel = models.CharField("papel", max_length=20, choices=Papel.choices, default=Papel.LIDER)
    igreja = models.ForeignKey(
        "igrejas.Igreja",
        verbose_name="igreja",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="usuarios",
    )
    is_active = models.BooleanField("ativo", default=True)
    criado_em = models.DateTimeField("criado em", auto_now_add=True)
    desativado_em = models.DateTimeField("desativado em", null=True, blank=True)
    # Prova do aceite dos Termos e do consentimento [RF-21, LGPD-03].
    termos_versao = models.CharField("versão dos termos aceitos", max_length=30, blank=True)
    termos_aceitos_em = models.DateTimeField("termos aceitos em", null=True, blank=True)
    consentimento_versao = models.CharField("versão do consentimento", max_length=30, blank=True)
    consentimento_em = models.DateTimeField("consentimento em", null=True, blank=True)
    # Incrementar invalida todas as sessões do usuário [RF-24].
    versao_sessao = models.PositiveIntegerField("versão da sessão", default=0)

    objects = UsuarioManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["nome"]

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(papel="COORDENACAO") | models.Q(igreja__isnull=False),
                name="usuario_igreja_obrigatoria_exceto_coordenacao",
            ),
        ]

    def __str__(self):
        return self.nome or self.email

    @property
    def is_staff(self):
        # Django Admin só para a Coordenação; o site do admin ainda exige MFA [SEC-26].
        return self.is_active and self.papel == Papel.COORDENACAO

    @property
    def mfa_obrigatorio(self) -> bool:
        return self.papel in PAPEIS_COM_MFA_OBRIGATORIO

    @property
    def mfa_ativo(self) -> bool:
        if self._state.adding:
            return False
        return DispositivoTOTP.objects.filter(user=self, confirmed=True).exists()

    def _get_session_auth_hash(self, secret=None):
        # Inclui versao_sessao: incrementá-la derruba todas as sessões [RF-24].
        return salted_hmac(
            "apps.contas.Usuario.get_session_auth_hash",
            f"{self.password}|{self.versao_sessao}",
            secret=secret,
            algorithm="sha256",
        ).hexdigest()

    def encerrar_todas_as_sessoes(self, commit=True):
        self.versao_sessao = models.F("versao_sessao") + 1
        if commit:
            self.save(update_fields=["versao_sessao"])
            self.refresh_from_db(fields=["versao_sessao"])


# ---------------------------------------------------------------------------
# Convite [RF-20, RF-25, RN-12, SEC-09]
# ---------------------------------------------------------------------------


class Convite(models.Model):
    VALIDADE = timedelta(hours=72)

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField("e-mail")
    papel = models.CharField("papel", max_length=20, choices=Papel.choices)
    igreja = models.ForeignKey(
        "igrejas.Igreja",
        verbose_name="igreja",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="convites",
    )
    token_hash = models.CharField("hash do token", max_length=64, unique=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)
    expira_em = models.DateTimeField("expira em")
    usado_em = models.DateTimeField("usado em", null=True, blank=True)
    revogado_em = models.DateTimeField("revogado em", null=True, blank=True)
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="criado por",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="convites_criados",
        help_text="Vazio quando criado pelo comando criar_coordenacao.",
    )

    class Meta:
        verbose_name = "convite"
        verbose_name_plural = "convites"
        ordering = ["-criado_em"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(papel="COORDENACAO") | models.Q(igreja__isnull=False),
                name="convite_igreja_obrigatoria_exceto_coordenacao",
            ),
            # RN-12: um único convite em aberto por e-mail.
            models.UniqueConstraint(
                fields=["email"],
                condition=models.Q(usado_em__isnull=True, revogado_em__isnull=True),
                name="convite_um_aberto_por_email",
            ),
        ]

    def __str__(self):
        return f"Convite {self.get_papel_display()} ({self.status})"

    @property
    def expirado(self) -> bool:
        return self.expira_em <= timezone.now()

    @property
    def status(self) -> str:
        if self.usado_em:
            return "usado"
        if self.revogado_em:
            return "revogado"
        if self.expirado:
            return "expirado"
        return "pendente"

    def valido(self) -> bool:
        return self.status == "pendente"

    @classmethod
    def validos(cls):
        return cls.objects.filter(
            usado_em__isnull=True, revogado_em__isnull=True, expira_em__gt=timezone.now()
        )

    @classmethod
    def buscar_valido(cls, token: str):
        """Convite válido para o token em claro, ou ``None``."""
        if not token:
            return None
        return cls.validos().filter(token_hash=hash_token(token)).first()


# ---------------------------------------------------------------------------
# Recuperação de senha [RF-23, SEC-09]
# ---------------------------------------------------------------------------


class TokenRecuperacaoSenha(models.Model):
    VALIDADE = timedelta(hours=1)

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tokens_recuperacao",
    )
    token_hash = models.CharField("hash do token", max_length=64, unique=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)
    expira_em = models.DateTimeField("expira em")
    usado_em = models.DateTimeField("usado em", null=True, blank=True)

    class Meta:
        verbose_name = "token de recuperação de senha"
        verbose_name_plural = "tokens de recuperação de senha"

    def __str__(self):
        return f"Token de recuperação ({'usado' if self.usado_em else 'aberto'})"

    @classmethod
    def validos(cls):
        return cls.objects.select_related("usuario").filter(
            usado_em__isnull=True, expira_em__gt=timezone.now(), usuario__is_active=True
        )

    @classmethod
    def buscar_valido(cls, token: str):
        if not token:
            return None
        return cls.validos().filter(token_hash=hash_token(token)).first()


# ---------------------------------------------------------------------------
# MFA [SEC-05]
# ---------------------------------------------------------------------------


def _somente_digitos(token) -> str:
    return "".join(str(token or "").split())


class DispositivoTOTP(ThrottlingMixin, Device):
    """TOTP (RFC 6238) com o segredo cifrado em repouso.

    Aceita ±1 intervalo de 30 s e recusa qualquer código de um intervalo já usado
    (``last_t``), o que impede reutilizar o mesmo código.
    """

    PASSO = 30
    DIGITOS = 6
    TOLERANCIA = 1
    BYTES_SEGREDO = 20  # 160 bits (RFC 4226 recomenda ≥ 128)

    segredo = CampoTextoCifrado("segredo (cifrado)")
    last_t = models.BigIntegerField(
        "último intervalo aceito", default=-1, help_text="Impede reutilizar um código."
    )

    class Meta(Device.Meta):
        verbose_name = "dispositivo TOTP"
        verbose_name_plural = "dispositivos TOTP"
        constraints = [
            models.UniqueConstraint(fields=["user"], name="totp_um_por_usuario"),
        ]

    @staticmethod
    def gerar_segredo() -> str:
        return secrets.token_bytes(DispositivoTOTP.BYTES_SEGREDO).hex()

    @property
    def chave(self) -> bytes:
        return bytes.fromhex(self.segredo)

    def get_throttle_factor(self):
        return 1

    def _intervalo_atual(self) -> int:
        return int(time.time()) // self.PASSO

    def codigo_para(self, intervalo: int) -> str:
        return f"{hotp(self.chave, intervalo, self.DIGITOS):0{self.DIGITOS}d}"

    def verify_token(self, token) -> bool:
        with transaction.atomic():
            # Trava a linha: dois envios simultâneos do mesmo código não passam.
            travado = type(self).objects.select_for_update().get(pk=self.pk)
            self.last_t = travado.last_t
            self.throttling_failure_count = travado.throttling_failure_count
            self.throttling_failure_timestamp = travado.throttling_failure_timestamp
            return self._verificar(token)

    def _verificar(self, token) -> bool:
        permitido, _ = self.verify_is_allowed()
        if not permitido:
            return False
        token = _somente_digitos(token)
        if len(token) != self.DIGITOS or not token.isdigit():
            self.throttle_increment()
            return False
        atual = self._intervalo_atual()
        aceito = None
        # Compara todos os candidatos em tempo constante, sem sair no primeiro acerto.
        for intervalo in range(atual - self.TOLERANCIA, atual + self.TOLERANCIA + 1):
            confere = hmac.compare_digest(self.codigo_para(intervalo), token)
            if confere and intervalo > self.last_t and aceito is None:
                aceito = intervalo
        if aceito is None:
            self.throttle_increment()
            return False
        self.last_t = aceito
        self.throttle_reset(commit=False)
        self.save(
            update_fields=["last_t", "throttling_failure_timestamp", "throttling_failure_count"]
        )
        return True


class DispositivoRecuperacao(ThrottlingMixin, Device):
    """Códigos de recuperação de uso único, guardados só como sha256."""

    QUANTIDADE = 10
    ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sem 0/O, 1/I
    TAMANHO = 12  # 32^12 = 60 bits

    class Meta(Device.Meta):
        verbose_name = "dispositivo de códigos de recuperação"
        verbose_name_plural = "dispositivos de códigos de recuperação"
        constraints = [
            models.UniqueConstraint(fields=["user"], name="recuperacao_um_por_usuario"),
        ]

    def get_throttle_factor(self):
        return 1

    @staticmethod
    def normalizar(codigo) -> str:
        return "".join(c for c in str(codigo or "").upper() if c.isalnum())

    @staticmethod
    def _hash(codigo_normalizado: str) -> str:
        return hashlib.sha256(codigo_normalizado.encode()).hexdigest()

    def gerar_codigos(self) -> list[str]:
        """Substitui todos os códigos e devolve os novos em claro (mostrados uma vez)."""
        self.codigos.all().delete()
        codigos = []
        for _ in range(self.QUANTIDADE):
            bruto = "".join(secrets.choice(self.ALFABETO) for _ in range(self.TAMANHO))
            codigos.append(f"{bruto[:4]}-{bruto[4:8]}-{bruto[8:]}")
        CodigoRecuperacao.objects.bulk_create(
            CodigoRecuperacao(dispositivo=self, codigo_hash=self._hash(self.normalizar(c)))
            for c in codigos
        )
        return codigos

    def restantes(self) -> int:
        return self.codigos.filter(usado_em__isnull=True).count()

    def verify_token(self, token) -> bool:
        with transaction.atomic():
            return self._verificar(token)

    def _verificar(self, token) -> bool:
        permitido, _ = self.verify_is_allowed()
        if not permitido:
            return False
        candidato = self.normalizar(token)
        if len(candidato) != self.TAMANHO:
            self.throttle_increment()
            return False
        digest = self._hash(candidato)
        encontrado = None
        for codigo in self.codigos.select_for_update().filter(usado_em__isnull=True):
            if hmac.compare_digest(codigo.codigo_hash, digest) and encontrado is None:
                encontrado = codigo
        if encontrado is None:
            self.throttle_increment()
            return False
        encontrado.usado_em = timezone.now()
        encontrado.save(update_fields=["usado_em"])
        self.throttle_reset()
        return True


class CodigoRecuperacao(models.Model):
    dispositivo = models.ForeignKey(
        DispositivoRecuperacao, on_delete=models.CASCADE, related_name="codigos"
    )
    codigo_hash = models.CharField("hash do código", max_length=64)
    usado_em = models.DateTimeField("usado em", null=True, blank=True)

    class Meta:
        verbose_name = "código de recuperação"
        verbose_name_plural = "códigos de recuperação"

    def __str__(self):
        return "Código de recuperação (usado)" if self.usado_em else "Código de recuperação"


# ---------------------------------------------------------------------------
# Bloqueio progressivo do django-axes [SEC-06]
# ---------------------------------------------------------------------------


class HistoricoBloqueio(models.Model):
    """Quantos bloqueios seguidos uma combinação conta + IP já sofreu.

    A chave é o sha256 de ``email|ip``: não guarda o e-mail nem o IP em claro.
    """

    chave = models.CharField(max_length=64, unique=True)
    bloqueios = models.PositiveIntegerField(default=0)
    ultimo_bloqueio_em = models.DateTimeField()

    class Meta:
        verbose_name = "histórico de bloqueio"
        verbose_name_plural = "históricos de bloqueio"

    def __str__(self):
        return f"{self.bloqueios} bloqueio(s)"
