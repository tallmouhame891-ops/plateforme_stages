"""Adresses principales du projet : chaque application a son propre fichier urls.py."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("comptes.urls")),
    path("offres/", include("offres.urls")),
    path("candidatures/", include("candidatures.urls")),
]
