"""Log de auditoria somente inserção [SEC-32, SEC-33].

A aplicação só insere. Alteração é bloqueada no modelo, no queryset e por um
trigger no banco. Remoção só pela rotina de retenção (``apagar_anteriores_a``).
"""

from django.conf import settings
from django.db import models


class AuditoriaSomenteInsercao(Exception):
    """Tentativa de alterar ou apagar um registro de auditoria."""


class RegistroAuditoriaQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise AuditoriaSomenteInsercao("Registros de auditoria não podem ser alterados.")

    def delete(self):
        raise AuditoriaSomenteInsercao(
            "Registros de auditoria só são apagados pela rotina de retenção."
        )

    def apagar_anteriores_a(self, limite) -> int:
        """Retenção (rotina diária): apaga os registros criados antes de ``limite``."""
        antigos = models.QuerySet(model=self.model, using=self.db).filter(criado_em__lt=limite)
        quantidade, _ = antigos.delete()
        return quantidade


class RegistroAuditoria(models.Model):
    id = models.BigAutoField(primary_key=True)
    ator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="ator",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="registros_auditoria",
        help_text="Vazio quando a ação é do sistema ou de alguém não identificado.",
    )
    acao = models.CharField("ação", max_length=60, db_index=True)
    objeto_tipo = models.CharField("tipo do objeto", max_length=60, blank=True)
    objeto_id = models.CharField("id do objeto", max_length=64, blank=True)
    detalhes = models.JSONField("detalhes (sem PII)", default=dict, blank=True)
    ip_truncado = models.CharField("IP truncado", max_length=64, blank=True)
    criado_em = models.DateTimeField("criado em", auto_now_add=True, db_index=True)

    objects = RegistroAuditoriaQuerySet.as_manager()

    class Meta:
        verbose_name = "registro de auditoria"
        verbose_name_plural = "registros de auditoria"
        ordering = ["-criado_em", "-id"]

    def __str__(self):
        return f"{self.acao} em {self.criado_em:%d/%m/%Y %H:%M}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise AuditoriaSomenteInsercao("Registros de auditoria não podem ser alterados.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AuditoriaSomenteInsercao(
            "Registros de auditoria só são apagados pela rotina de retenção."
        )
