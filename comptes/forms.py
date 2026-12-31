"""Formulaires de l'application comptes."""
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import Entreprise, Etudiant, Utilisateur


class BootstrapMixin:
    """Ajoute les classes CSS Bootstrap à tous les champs d'un formulaire."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            if isinstance(champ.widget, forms.Select):
                champ.widget.attrs["class"] = "form-select"
            else:
                champ.widget.attrs["class"] = "form-control"


class InscriptionForm(BootstrapMixin, UserCreationForm):
    """Inscription publique : seuls les rôles étudiant et entreprise sont proposés.

    Un administrateur ne peut jamais s'inscrire par ce formulaire (règle R2).
    """

    ROLE_CHOICES = [
        (Utilisateur.ROLE_ETUDIANT, "Étudiant"),
        (Utilisateur.ROLE_ENTREPRISE, "Entreprise"),
    ]

    email = forms.EmailField(label="Adresse électronique")
    role = forms.ChoiceField(choices=ROLE_CHOICES, label="Je suis")

    class Meta(UserCreationForm.Meta):
        model = Utilisateur
        fields = ("username", "email", "role")

    def save(self, commit=True):
        utilisateur = super().save(commit=False)
        utilisateur.role = self.cleaned_data["role"]
        if commit:
            # Tout ou rien : pas de compte sans son profil (règle R3).
            with transaction.atomic():
                utilisateur.save()
                if utilisateur.role == Utilisateur.ROLE_ETUDIANT:
                    Etudiant.objects.create(utilisateur=utilisateur)
                else:
                    Entreprise.objects.create(
                        utilisateur=utilisateur, nom=utilisateur.username
                    )
        return utilisateur


class ProfilEtudiantForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Etudiant
        fields = ("formation", "competences")


class ProfilEntrepriseForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Entreprise
        fields = ("nom", "secteur", "description", "ville")
