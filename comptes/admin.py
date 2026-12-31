"""Administration des comptes : gestion des utilisateurs et des profils."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Entreprise, Etudiant, Utilisateur

admin.site.site_header = "Plateforme de stages - Administration"
admin.site.site_title = "Administration"
admin.site.index_title = "Gestion de la plateforme"


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    list_display = ("username", "email", "role", "is_active", "is_staff")
    list_filter = UserAdmin.list_filter + ("role",)
    search_fields = ("username", "email")
    fieldsets = UserAdmin.fieldsets + (("Rôle", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Rôle", {"fields": ("role",)}),)
    actions = ["desactiver_comptes", "activer_comptes"]

    @admin.action(description="Désactiver les comptes sélectionnés")
    def desactiver_comptes(self, request, queryset):
        # On ne se désactive jamais soi-même.
        queryset.exclude(pk=request.user.pk).update(is_active=False)

    @admin.action(description="Activer les comptes sélectionnés")
    def activer_comptes(self, request, queryset):
        queryset.update(is_active=True)


@admin.register(Etudiant)
class EtudiantAdmin(admin.ModelAdmin):
    list_display = ("utilisateur", "formation")
    search_fields = ("utilisateur__username", "formation")


@admin.register(Entreprise)
class EntrepriseAdmin(admin.ModelAdmin):
    list_display = ("nom", "secteur", "ville", "utilisateur")
    list_filter = ("secteur",)
    search_fields = ("nom", "ville")
