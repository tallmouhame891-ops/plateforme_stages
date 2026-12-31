"""Commande : python manage.py charger_demo

Crée des comptes, des offres et des candidatures de démonstration (utile pour la
soutenance et les captures d'écran). Peut être relancée sans créer de doublons.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from candidatures.models import Candidature
from comptes.models import Entreprise, Etudiant, Utilisateur
from offres.models import Offre

MOT_DE_PASSE = "Demo2026!pass"


class Command(BaseCommand):
    help = "Crée des comptes, offres et candidatures de démonstration."

    def _compte(self, nom, role):
        utilisateur, _ = Utilisateur.objects.get_or_create(
            username=nom, defaults={"role": role, "email": f"{nom}@demo.sn"}
        )
        utilisateur.role = role
        utilisateur.set_password(MOT_DE_PASSE)
        utilisateur.save()
        return utilisateur

    def _etudiant(self, nom, formation, competences):
        utilisateur = self._compte(nom, Utilisateur.ROLE_ETUDIANT)
        profil, _ = Etudiant.objects.get_or_create(utilisateur=utilisateur)
        profil.formation = formation
        profil.competences = competences
        profil.save()
        return profil

    def _entreprise(self, nom_compte, nom, secteur, ville, description):
        utilisateur = self._compte(nom_compte, Utilisateur.ROLE_ENTREPRISE)
        profil, _ = Entreprise.objects.get_or_create(
            utilisateur=utilisateur, defaults={"nom": nom}
        )
        profil.nom = nom
        profil.secteur = secteur
        profil.ville = ville
        profil.description = description
        profil.save()
        return profil

    def _offre(self, entreprise, titre, type_offre, localisation, jours):
        offre, _ = Offre.objects.get_or_create(
            entreprise=entreprise,
            titre=titre,
            defaults={
                "description": f"{titre} au sein de {entreprise.nom}.",
                "type_offre": type_offre,
                "secteur": entreprise.secteur,
                "localisation": localisation,
                "date_limite": timezone.localdate() + timedelta(days=jours),
            },
        )
        return offre

    def _administrateur(self):
        utilisateur, _ = Utilisateur.objects.get_or_create(
            username="admin", defaults={"email": "admin@demo.sn"}
        )
        utilisateur.is_staff = True
        utilisateur.is_superuser = True
        utilisateur.set_password(MOT_DE_PASSE)
        utilisateur.save()  # le rôle devient automatiquement "administrateur"
        return utilisateur

    @transaction.atomic
    def handle(self, *args, **options):
        self._administrateur()
        etu1 = self._etudiant(
            "etudiant1", "Licence 3 Informatique de Gestion", "Python, Django, HTML, CSS"
        )
        etu2 = self._etudiant(
            "etudiant2", "Master 1 Finance", "Excel, comptabilité, analyse de données"
        )
        tech = self._entreprise(
            "entreprise1", "TechSenegal", "informatique", "Dakar",
            "Société de développement logiciel.",
        )
        banque = self._entreprise(
            "entreprise2", "Banque Horizon", "finance", "Thiès",
            "Banque de détail et de proximité.",
        )

        o1 = self._offre(tech, "Stage développeur web Django", Offre.TYPE_STAGE, "Dakar", 30)
        o2 = self._offre(tech, "Développeur Python junior", Offre.TYPE_EMPLOI, "Dakar", 45)
        o3 = self._offre(banque, "Stage analyste financier", Offre.TYPE_STAGE, "Thiès", 20)
        self._offre(banque, "Chargé de clientèle", Offre.TYPE_EMPLOI, "Thiès", 60)

        for etudiant, offre, statut in (
            (etu1, o1, Candidature.STATUT_EN_COURS),
            (etu1, o2, Candidature.STATUT_SOUMISE),
            (etu2, o3, Candidature.STATUT_ACCEPTEE),
            (etu2, o1, Candidature.STATUT_REFUSEE),
        ):
            Candidature.objects.get_or_create(
                etudiant=etudiant, offre=offre, defaults={"statut": statut}
            )

        self.stdout.write("Données de démonstration prêtes.")
        self.stdout.write(f"Mot de passe de tous les comptes de démo : {MOT_DE_PASSE}")
        self.stdout.write("Administrateur : admin")
        self.stdout.write("Étudiants : etudiant1, etudiant2")
        self.stdout.write("Entreprises : entreprise1, entreprise2")
