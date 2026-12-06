from django.apps import AppConfig


class ContasConfig(AppConfig):
    name = "apps.contas"
    verbose_name = "Contas"

    def ready(self):
        from apps.contas import sinais  # noqa: F401 — conecta os receivers
