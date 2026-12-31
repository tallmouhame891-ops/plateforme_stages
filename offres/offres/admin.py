"""Administration des offres : modération par l'administrateur."""
from django.contrib import admin

from .models import Offre


@admin.register(Offre)
class OffreAdmin(admin.ModelAdmin):
    list_display = (
        "titre",
        "entreprise",
        "type_offre",
        "secteur",
        "localisation",
        "date_limite",
        "statut",
    )
    list_filter = ("statut", "type_offre", "secteur")
    search_fields = ("titre", "description", "localisation", "entreprise__nom")
    actions = ["masquer_offres", "publier_offres"]

    @admin.action(description="Masquer les offres sélectionnées")
    def masquer_offres(self, request, queryset):
        queryset.update(statut=Offre.STATUT_MASQUEE)

    @admin.action(description="Publier (rouvrir) les offres sélectionnées")
    def publier_offres(self, request, queryset):
        queryset.update(statut=Offre.STATUT_OUVERTE)
