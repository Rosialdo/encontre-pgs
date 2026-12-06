from django.shortcuts import render


def ola(request):
    return render(request, "publico/ola.html")
