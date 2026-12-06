from django.db import models

from apps.core.campos import CampoTextoCifrado


class ModeloCifrado(models.Model):
    texto = CampoTextoCifrado(null=True, blank=True)

    def __str__(self):
        return f"ModeloCifrado {self.pk}"
