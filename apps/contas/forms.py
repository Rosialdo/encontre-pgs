"""Formulários de contas. Mensagens de erro de login/recuperação genéricas [SEC-08]."""

import re
from types import SimpleNamespace

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import password_validators_help_texts
from django.contrib.auth.password_validation import validate_password as _validate_password
from django.core.exceptions import ValidationError

from apps.contas.models import Papel, Usuario
from apps.contas.permissoes import papeis_convidaveis, pode_convidar
from apps.contas.validadores import MINIMO_SEM_MFA
from apps.igrejas.models import Igreja

RE_TELEFONE = re.compile(r"^\+?[\d\s().-]{8,20}$")
MENSAGEM_LOGIN = "E-mail ou senha incorretos."


def _campo_senha(rotulo, autocomplete="new-password", obrigatorio=True):
    return forms.CharField(
        label=rotulo,
        strip=False,
        required=obrigatorio,
        widget=forms.PasswordInput(attrs={"autocomplete": autocomplete}),
    )


def _ajuda_senha():
    return " ".join(password_validators_help_texts())


class FormularioEntrar(AuthenticationForm):
    username = forms.EmailField(
        label="E-mail",
        widget=forms.EmailInput(attrs={"autocomplete": "username", "autofocus": True}),
    )
    password = _campo_senha("Senha", autocomplete="current-password")

    error_messages = {
        "invalid_login": MENSAGEM_LOGIN,
        "inactive": MENSAGEM_LOGIN,
    }

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


class _ComConfirmacaoDeSenha(forms.Form):
    """Campos ``senha1``/``senha2`` validados contra o usuário de ``usuario_para_validar()``."""

    senha1 = _campo_senha("Nova senha")
    senha2 = _campo_senha("Repita a nova senha")

    def usuario_para_validar(self):
        raise NotImplementedError

    def clean(self):
        dados = super().clean()
        senha1, senha2 = dados.get("senha1"), dados.get("senha2")
        if senha1 and senha2 and senha1 != senha2:
            self.add_error("senha2", "As senhas não conferem.")
        elif senha1:
            try:
                _validate_password(senha1, self.usuario_para_validar())
            except ValidationError as erro:
                self.add_error("senha1", erro)
        return dados


class FormularioAceitarConvite(_ComConfirmacaoDeSenha):
    nome = forms.CharField(
        label="Nome", max_length=150, widget=forms.TextInput(attrs={"autocomplete": "name"})
    )
    telefone = forms.CharField(
        label="Telefone (opcional)",
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel"}),
    )
    senha1 = _campo_senha("Senha")
    senha2 = _campo_senha("Repita a senha")
    # Caixas separadas e NÃO pré-marcadas [RF-21, CLAUDE §5.8].
    aceito_termos = forms.BooleanField(label="Li e aceito os Termos de Uso", required=True)
    consentimento = forms.BooleanField(
        label="Dou meu consentimento para o tratamento dos meus dados, conforme o texto acima",
        required=True,
    )

    field_order = ["nome", "telefone", "senha1", "senha2", "aceito_termos", "consentimento"]

    def __init__(self, *args, convite, **kwargs):
        self.convite = convite
        super().__init__(*args, **kwargs)
        self.fields["senha1"].help_text = _ajuda_senha()

    def clean_telefone(self):
        telefone = self.cleaned_data["telefone"].strip()
        if telefone and not RE_TELEFONE.match(telefone):
            raise ValidationError("Informe um telefone válido, com DDD.")
        return telefone

    def usuario_para_validar(self):
        return Usuario(
            email=self.convite.email,
            nome=self.cleaned_data.get("nome", ""),
            papel=self.convite.papel,
            igreja=self.convite.igreja,
        )


class FormularioCodigoMFA(forms.Form):
    codigo = forms.CharField(
        label="Código",
        max_length=20,
        widget=forms.TextInput(
            attrs={"autocomplete": "one-time-code", "inputmode": "text", "autofocus": True}
        ),
        help_text="Código de 6 dígitos do aplicativo ou um código de recuperação.",
    )


class FormularioAtivarMFA(forms.Form):
    codigo = forms.CharField(
        label="Código de 6 dígitos",
        max_length=10,
        widget=forms.TextInput(
            attrs={"autocomplete": "one-time-code", "inputmode": "numeric", "autofocus": True}
        ),
    )


class FormularioTrocarSenha(_ComConfirmacaoDeSenha):
    senha_atual = _campo_senha("Senha atual", autocomplete="current-password")

    field_order = ["senha_atual", "senha1", "senha2"]

    def __init__(self, *args, usuario, **kwargs):
        self.usuario = usuario
        super().__init__(*args, **kwargs)
        self.fields["senha1"].help_text = _ajuda_senha()

    def clean_senha_atual(self):
        senha = self.cleaned_data["senha_atual"]
        if not self.usuario.check_password(senha):
            raise ValidationError("Senha atual incorreta.")
        return senha

    def usuario_para_validar(self):
        return self.usuario


class FormularioDesativarMFA(forms.Form):
    """Só para quem não tem MFA obrigatório (Líder).

    Sem MFA a senha é o único fator: se a atual tiver menos de 15 caracteres,
    exige uma nova com 15 ou mais no mesmo envio [SEC-01].
    """

    senha_atual = _campo_senha("Senha atual", autocomplete="current-password")
    codigo = forms.CharField(label="Código de 6 dígitos do aplicativo", max_length=10)
    senha1 = _campo_senha(
        f"Nova senha (obrigatória se a atual tiver menos de {MINIMO_SEM_MFA} caracteres)",
        obrigatorio=False,
    )
    senha2 = _campo_senha("Repita a nova senha", obrigatorio=False)

    def __init__(self, *args, usuario, dispositivo, **kwargs):
        self.usuario = usuario
        self.dispositivo = dispositivo
        super().__init__(*args, **kwargs)

    def clean_senha_atual(self):
        senha = self.cleaned_data["senha_atual"]
        if not self.usuario.check_password(senha):
            raise ValidationError("Senha atual incorreta.")
        return senha

    def clean(self):
        dados = super().clean()
        atual = dados.get("senha_atual")
        senha1, senha2 = dados.get("senha1"), dados.get("senha2")
        if atual is None:
            return dados
        precisa_nova = len(atual) < MINIMO_SEM_MFA
        if precisa_nova and not senha1:
            self.add_error(
                "senha1",
                f"Sem a verificação em duas etapas a senha precisa ter pelo menos "
                f"{MINIMO_SEM_MFA} caracteres. Defina uma nova senha.",
            )
        if senha1:
            if senha1 != senha2:
                self.add_error("senha2", "As senhas não conferem.")
            else:
                sem_mfa = SimpleNamespace(
                    nome=self.usuario.nome,
                    email=self.usuario.email,
                    mfa_obrigatorio=False,
                    mfa_ativo=False,
                )
                try:
                    _validate_password(senha1, sem_mfa)
                except ValidationError as erro:
                    self.add_error("senha1", erro)
        # O código só é conferido (e consumido) quando todo o resto está certo.
        if not self.errors and not self.dispositivo.verify_token(dados.get("codigo")):
            self.add_error("codigo", "Código inválido.")
        return dados


class FormularioRecuperarSenha(forms.Form):
    email = forms.EmailField(
        label="E-mail", widget=forms.EmailInput(attrs={"autocomplete": "email"})
    )


class FormularioRedefinirSenha(_ComConfirmacaoDeSenha):
    def __init__(self, *args, usuario, **kwargs):
        self.usuario = usuario
        super().__init__(*args, **kwargs)
        self.fields["senha1"].help_text = _ajuda_senha()

    def usuario_para_validar(self):
        return self.usuario


class FormularioConvite(forms.Form):
    email = forms.EmailField(label="E-mail da pessoa convidada")
    papel = forms.ChoiceField(label="Papel")
    igreja = forms.ModelChoiceField(label="Igreja", queryset=Igreja.objects.none())

    def __init__(self, *args, ator, **kwargs):
        self.ator = ator
        super().__init__(*args, **kwargs)
        papeis = papeis_convidaveis(ator)
        self.fields["papel"].choices = [(p, Papel(p).label) for p in papeis]
        if ator.papel == Papel.COORDENACAO:
            self.fields["igreja"].queryset = Igreja.objects.filter(ativa=True)
        else:
            # Admin de Igreja convida só para a própria igreja: o campo nem aparece.
            del self.fields["igreja"]
            if len(papeis) == 1:
                self.fields["papel"].initial = papeis[0]

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean(self):
        dados = super().clean()
        if "igreja" not in self.fields:
            dados["igreja"] = self.ator.igreja
        papel, igreja = dados.get("papel"), dados.get("igreja")
        if papel and igreja is not None and not pode_convidar(self.ator, papel, igreja):
            raise ValidationError("Você não pode convidar para este papel ou igreja.")
        return dados
