from django.shortcuts import render

from apps.privacidade.textos import texto_vigente


def termos(request):
    return render(request, "privacidade/texto_legal.html", {"texto": texto_vigente("termos")})


def consentimento(request):
    return render(
        request, "privacidade/texto_legal.html", {"texto": texto_vigente("consentimento")}
    )
