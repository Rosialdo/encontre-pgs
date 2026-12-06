"""Mixins de permissão do painel [SEC-10, CLAUDE §6.6].

Toda view do painel herda de ``PorEscopoMixin`` e implementa
``filtrar_por_escopo()``. Um objeto fora do escopo vira 404, nunca 403.
"""

from django.contrib.auth.mixins import LoginRequiredMixin


class PorEscopoMixin(LoginRequiredMixin):
    def filtrar_por_escopo(self, queryset):
        raise NotImplementedError(
            f"{type(self).__name__} precisa implementar filtrar_por_escopo(queryset)."
        )

    def get_queryset(self):
        return self.filtrar_por_escopo(super().get_queryset())
