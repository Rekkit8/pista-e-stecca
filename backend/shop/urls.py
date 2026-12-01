# Mappa gli indirizzi API del negozio alle viste che li gestiscono.
from django.urls import path

from . import views

urlpatterns = [
    # Catalogo (pubblico)
    path("categorie/", views.CategoriaListView.as_view()),
    path("marche/", views.MarcaListView.as_view()),
    path("prodotti/", views.ProdottoListView.as_view()),
    path("prodotti/<int:pk>/immagine/", views.ImmagineProdottoView.as_view()),
    path("prodotti/<slug:slug>/", views.ProdottoDetailView.as_view()),
    # Carrello
    path("carrello/", views.CarrelloView.as_view()),
    path("carrello/elementi/", views.CarrelloAggiungiView.as_view()),
    path("carrello/elementi/<int:pk>/", views.CarrelloElementoView.as_view()),
    # Ordini del cliente
    path("ordini/", views.OrdineListView.as_view()),
    path("ordini/checkout/", views.CheckoutView.as_view()),
    path("ordini/<int:pk>/", views.OrdineDetailView.as_view()),
    # Gestione (solo gestori)
    path("gestione/prodotti/", views.ProdottoGestioneListView.as_view()),
    path("gestione/prodotti/<int:pk>/", views.ProdottoGestioneDetailView.as_view()),
    path("gestione/ordini/", views.OrdineGestioneListView.as_view()),
    path("gestione/ordini/<int:pk>/stato/", views.OrdineStatoGestioneView.as_view()),
    path("gestione/statistiche/", views.StatisticheGestioneView.as_view()),
    path("gestione/magazzino/", views.RiordinoGestioneListView.as_view()),
    path("gestione/riordini/<int:pk>/ricevuto/", views.RiordinoRicevutoView.as_view()),
    path("gestione/utenti/", views.UtentiGestioneView.as_view()),
    path("gestione/utenti/<int:utente_id>/", views.UtentiGestioneView.as_view()),
]
