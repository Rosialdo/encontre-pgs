import uuid

from django.db import models


class Igreja(models.Model):
    """Igreja (templo). Versão mínima do M0 (ver docs/DECISOES.md, D-M0-02).

    Endereço, ponto e horários de culto entram no M2 [RF-50].
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nome = models.CharField("nome", max_length=150)
    slug = models.SlugField("slug", max_length=160, unique=True)
    ativa = models.BooleanField("ativa", default=True)

    class Meta:
        verbose_name = "igreja"
        verbose_name_plural = "igrejas"
        ordering = ["nome"]

    def __str__(self):
        return self.nome
