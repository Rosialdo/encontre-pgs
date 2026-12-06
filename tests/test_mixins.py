"""Mixin de autorização no queryset [SEC-10, CLAUDE §6.6]."""

import pytest
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory
from django.views.generic import ListView

from apps.core.mixins import PorEscopoMixin
from apps.igrejas.models import Igreja


class ViewSemEscopo(PorEscopoMixin, ListView):
    model = Igreja


class ViewComEscopo(PorEscopoMixin, ListView):
    model = Igreja

    def filtrar_por_escopo(self, queryset):
        return queryset.none()


def _view(classe):
    view = classe()
    view.setup(RequestFactory().get("/"))
    return view


def test_subclasse_sem_escopo_falha():
    with pytest.raises(NotImplementedError):
        _view(ViewSemEscopo).get_queryset()


@pytest.mark.django_db
def test_subclasse_com_escopo_filtra():
    Igreja.objects.create(nome="Igreja Fictícia", slug="igreja-ficticia")
    assert list(_view(ViewComEscopo).get_queryset()) == []


def test_anonimo_e_redirecionado_ao_login():
    request = RequestFactory().get("/painel/x/")
    request.user = AnonymousUser()
    resposta = ViewComEscopo.as_view()(request)
    assert resposta.status_code == 302
