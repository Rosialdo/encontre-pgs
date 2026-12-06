"""Cria um convite de Coordenação e mostra o link SÓ neste terminal [RF-20].

Nem a primeira conta é criada com senha digitada no terminal: ela nasce por
convite, como todas, e ativa o MFA no fluxo normal. O link não vai para log,
e-mail nem auditoria (a auditoria registra apenas que o convite foi criado).
"""

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email

from apps.contas.emails import link_convite
from apps.contas.models import Papel, Usuario
from apps.contas.servicos import ErroConvite, criar_convite


class Command(BaseCommand):
    help = "Gera um convite de Coordenação e mostra o link de ativação (válido por 72 h)."

    def add_arguments(self, parser):
        parser.add_argument("email", help="E-mail de quem vai assumir a Coordenação.")
        parser.add_argument(
            "--confirmar",
            action="store_true",
            help="Obrigatório se já existir uma Coordenação ativa.",
        )

    def handle(self, *args, email, confirmar, **options):
        email = (email or "").strip().lower()
        try:
            validate_email(email)
        except ValidationError as erro:
            raise CommandError("E-mail inválido.") from erro
        existe = Usuario.objects.filter(papel=Papel.COORDENACAO, is_active=True).exists()
        if existe and not confirmar:
            raise CommandError(
                "Já existe uma Coordenação ativa. Use --confirmar para convidar outra pessoa."
            )
        try:
            convite, token = criar_convite(None, email, Papel.COORDENACAO, None)
        except ErroConvite as erro:
            raise CommandError(str(erro)) from erro
        validade = int(convite.VALIDADE.total_seconds() // 3600)
        self.stdout.write(f"Convite de Coordenação criado. Válido por {validade} horas.")
        self.stdout.write("Envie o link abaixo à pessoa por um canal seguro:")
        self.stdout.write(link_convite(token))
