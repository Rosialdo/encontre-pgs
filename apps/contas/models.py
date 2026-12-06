"""Usuário customizado (AUTH_USER_MODEL).

Versão mínima do M0 (docs/DECISOES.md, D-M0-01): existe agora para que a
primeira migration já use o modelo definitivo. Convite, MFA, termos e
recuperação de senha entram no M1 [RF-20…26, SEC-01…09].
"""

import uuid

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models


class Papel(models.TextChoices):
    COORDENACAO = "COORDENACAO", "Coordenação"
    ADMIN_IGREJA = "ADMIN_IGREJA", "Admin de Igreja"
    LIDER = "LIDER", "Líder de PG"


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
        # Django Admin só para a Coordenação [SEC-26]; MFA obrigatório entra no M1.
        return self.is_active and self.papel == Papel.COORDENACAO
