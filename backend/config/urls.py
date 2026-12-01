# Collega gli indirizzi principali alle applicazioni Django.
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Pista & Stecca - gestione"
admin.site.site_title = "Pista & Stecca"
admin.site.index_title = "Pannello di gestione"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("shop.urls")),
]
