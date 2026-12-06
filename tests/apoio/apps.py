from django.apps import AppConfig


class ApoioConfig(AppConfig):
    """App usado só nos testes (não entra em produção)."""

    name = "tests.apoio"
    label = "apoio"
