from django.urls import path

from apps.privacidade import views

app_name = "privacidade"

urlpatterns = [
    path("termos/", views.termos, name="termos"),
    path("consentimento/", views.consentimento, name="consentimento"),
]
