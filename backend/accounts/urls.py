# Mappa gli indirizzi API di autenticazione alle rispettive viste.
from django.urls import path

from . import views

urlpatterns = [
    path("csrf/", views.CsrfView.as_view()),
    path("me/", views.MeView.as_view()),
    path("registrazione/", views.RegistrazioneView.as_view()),
    path("conferma/", views.ConfermaView.as_view()),
    path("login/", views.LoginView.as_view()),
    path("logout/", views.LogoutView.as_view()),
    path("recupero-password/", views.RecuperoPasswordView.as_view()),
    path("reimposta-password/", views.ReimpostaPasswordView.as_view()),
]
