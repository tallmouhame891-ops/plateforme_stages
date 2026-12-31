"""Fonctions utilitaires partagées par les tests de toutes les applications."""
from datetime import timedelta

from django.utils import timezone

from comptes.models import Entreprise, Etudiant, Utilisateur
from offres.models import Offre

MDP = "Stage2026!xyz"


def creer_etudiant(nom="etu", formation="", competences=""):
    utilisateur = Utilisateur.objects.create_user(
        username=nom, password=MDP, role=Utilisateur.ROLE_ETUDIANT
    )
    return Etudiant.objects.create(
        utilisateur=utilisateur, formation=formation, competences=competences
    )


def creer_entreprise(nom="acme"):
    utilisateur = Utilisateur.objects.create_user(
        username=nom, password=MDP, role=Utilisateur.ROLE_ENTREPRISE
    )
    return Entreprise.objects.create(utilisateur=utilisateur, nom=nom)


def creer_admin(nom="chef"):
    return Utilisateur.objects.create_superuser(username=nom, password=MDP)


def creer_offre(entreprise, **extra):
    """Crée une offre ouverte valable 10 jours, modifiable via **extra."""
    donnees = {
        "titre": "Stage web",
        "description": "Développement Django",
        "type_offre": Offre.TYPE_STAGE,
        "secteur": "informatique",
        "localisation": "Dakar",
        "date_limite": timezone.localdate() + timedelta(days=10),
    }
    donnees.update(extra)
    return Offre.objects.create(entreprise=entreprise, **donnees)
