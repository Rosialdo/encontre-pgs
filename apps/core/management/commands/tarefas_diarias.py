"""Rotina diária (supercronic, 03:00) [CLAUDE §5.11].

M1: retenção de convites, tokens de senha, auditoria e tentativas de login.
Expiração de PGs e solicitações entram nos marcos seguintes (M3, M5, M6).
"""

from datetime import timedelta

from axes.models import AccessAttempt, AccessFailureLog, AccessLog
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.auditoria.models import RegistroAuditoria
from apps.auditoria.servicos import registrar
from apps.contas.models import Convite, HistoricoBloqueio, TokenRecuperacaoSenha

RETENCAO_CONVITE = timedelta(days=30)  # após expirar
RETENCAO_AUDITORIA = timedelta(days=183)  # 6 meses
RETENCAO_TENTATIVAS_LOGIN = timedelta(days=30)


class Command(BaseCommand):
    help = "Executa as rotinas diárias de expiração e retenção."

    def handle(self, *args, **options):
        agora = timezone.now()
        with transaction.atomic():
            contagens = {
                "convites": Convite.objects.filter(expira_em__lt=agora - RETENCAO_CONVITE).delete()[
                    0
                ],
                "tokens_senha": TokenRecuperacaoSenha.objects.filter(expira_em__lt=agora).delete()[
                    0
                ],
                "auditoria": RegistroAuditoria.objects.apagar_anteriores_a(
                    agora - RETENCAO_AUDITORIA
                ),
                "tentativas_login": AccessAttempt.objects.filter(
                    attempt_time__lt=agora - RETENCAO_TENTATIVAS_LOGIN
                ).delete()[0]
                + AccessFailureLog.objects.filter(
                    attempt_time__lt=agora - RETENCAO_TENTATIVAS_LOGIN
                ).delete()[0]
                + AccessLog.objects.filter(
                    attempt_time__lt=agora - RETENCAO_TENTATIVAS_LOGIN
                ).delete()[0],
                "historico_bloqueio": HistoricoBloqueio.objects.filter(
                    ultimo_bloqueio_em__lt=agora - RETENCAO_TENTATIVAS_LOGIN
                ).delete()[0],
            }
            registrar(None, "rotina_executada", None, contagens)
        resumo = ", ".join(f"{chave}={valor}" for chave, valor in contagens.items())
        self.stdout.write(f"tarefas_diarias: {resumo}")
