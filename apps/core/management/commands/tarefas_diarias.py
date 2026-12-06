"""Rotina diária (supercronic, 03:00).

Esqueleto do M0: as rotinas de expiração e retenção entram no M6
[RF-60…65].
"""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Executa as rotinas diárias de expiração e retenção."

    def handle(self, *args, **options):
        self.stdout.write("tarefas_diarias: nenhuma rotina implementada ainda (M6).")
