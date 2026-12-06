"""Campo de texto cifrado em repouso com MultiFernet [SEC-12, LGPD-11].

A primeira chave de ``settings.FIELD_ENCRYPTION_KEYS`` cifra; todas decifram.
Para rotacionar: coloque a chave nova na frente, regrave os registros e
depois remova a antiga. O valor fica em ``bytea`` e não pode ser filtrado.
"""

from functools import lru_cache

from cryptography.fernet import Fernet, MultiFernet
from django import forms
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import models


@lru_cache(maxsize=8)
def _multifernet(chaves: tuple[str, ...]) -> MultiFernet:
    if not chaves:
        raise ImproperlyConfigured("FIELD_ENCRYPTION_KEYS não está configurada.")
    try:
        return MultiFernet([Fernet(chave.encode()) for chave in chaves])
    except ValueError as erro:
        raise ImproperlyConfigured("FIELD_ENCRYPTION_KEYS contém chave Fernet inválida.") from erro


def cifrador() -> MultiFernet:
    return _multifernet(tuple(getattr(settings, "FIELD_ENCRYPTION_KEYS", ()) or ()))


class CampoTextoCifrado(models.BinaryField):
    description = "Texto cifrado com MultiFernet"

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("editable", True)
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs.pop("editable", None)
        return name, path, args, kwargs

    def get_prep_value(self, value):
        if value is None:
            return None
        return cifrador().encrypt(str(value).encode())

    def get_db_prep_value(self, value, connection, prepared=False):
        if not prepared:
            value = self.get_prep_value(value)
        return value

    def from_db_value(self, value, expression, connection):
        if value is None:
            return None
        return cifrador().decrypt(bytes(value)).decode()

    def to_python(self, value):
        return value

    def value_to_string(self, obj):
        # Nunca serializa o texto em claro (dumpdata, fixtures).
        return ""

    def get_lookup(self, lookup_name):
        if lookup_name != "isnull":
            return None
        return super().get_lookup(lookup_name)

    def formfield(self, **kwargs):
        defaults = {"form_class": forms.CharField, "widget": forms.Textarea}
        defaults.update(kwargs)
        return models.Field.formfield(self, **defaults)
