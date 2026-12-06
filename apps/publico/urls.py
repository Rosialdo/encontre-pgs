from django.urls import path

from apps.publico import views

app_name = "publico"

urlpatterns = [
    path("", views.ola, name="ola"),
]
