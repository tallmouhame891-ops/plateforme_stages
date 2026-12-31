"""Formulaires de l'application offres."""
from django import forms
from django.utils import timezone

from comptes.forms import BootstrapMixin
from comptes.models import SECTEUR_CHOICES

from .models import Offre


class OffreForm(BootstrapMixin, forms.ModelForm):
    """Création et modification d'une offre (l'entreprise est ajoutée par la vue)."""

    class Meta:
        model = Offre
        fields = (
            "titre",
            "description",
            "type_offre",
            "secteur",
            "localisation",
            "date_limite",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 6}),
            # Format ISO obligatoire pour que le champ date du navigateur soit rempli.
            "date_limite": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def clean_date_limite(self):
        date_limite = self.cleaned_data["date_limite"]
        nouvelle_date = (
            self.instance.pk is None or date_limite != self.instance.date_limite
        )
        if nouvelle_date and date_limite < timezone.localdate():
            raise forms.ValidationError("La date limite ne peut pas être dans le passé.")
        return date_limite


class FiltreOffresForm(BootstrapMixin, forms.Form):
    """Recherche d'offres (méthode GET) : type, secteur, localisation, date limite."""

    q = forms.CharField(required=False, label="Mot-clé")
    type_offre = forms.ChoiceField(
        required=False,
        label="Type",
        choices=[("", "Tous les types")] + Offre.TYPE_CHOICES,
    )
    secteur = forms.ChoiceField(
        required=False,
        label="Secteur",
        choices=[("", "Tous les secteurs")] + SECTEUR_CHOICES,
    )
    localisation = forms.CharField(required=False, label="Lieu")
    date_limite_avant = forms.DateField(
        required=False,
        label="Date limite avant le",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
