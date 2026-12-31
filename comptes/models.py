"""Modèles de l'application comptes : utilisateurs et profils.

Poo : Utilisateur HÉRITE de AbstractUser (authentification fournie par Django) et
ajoute seulement le rôle. Etudiant et Entreprise sont des profils reliés à un
Utilisateur par un lien un-à-un.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models

SECTEUR_CHOICES = [
    ("informatique", "Informatique et numérique"),
    ("finance", "Banque, finance et assurance"),
    ("sante", "Santé"),
    ("education", "Éducation et formation"),
    ("commerce", "Commerce et distribution"),
    ("industrie", "Industrie et BTP"),
    ("autre", "Autre"),
]


class Utilisateur(AbstractUser):
    """Compte de connexion commun aux étudiants, entreprises et administrateurs."""

    ROLE_ETUDIANT = "etudiant"
    ROLE_ENTREPRISE = "entreprise"
    ROLE_ADMIN = "admin"

    ROLE_CHOICES = [
        (ROLE_ETUDIANT, "Étudiant"),
        (ROLE_ENTREPRISE, "Entreprise"),
        (ROLE_ADMIN, "Administrateur"),
    ]

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_ETUDIANT,
    )

    def save(self, *args, **kwargs):
        """Un super-utilisateur est toujours un administrateur de la plateforme."""
        if self.is_superuser:
            self.role = self.ROLE_ADMIN
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    # --- Aides sur le rôle (utilisées dans les vues et les templates) ---
    @property
    def est_etudiant(self):
        return self.role == self.ROLE_ETUDIANT

    @property
    def est_entreprise(self):
        return self.role == self.ROLE_ENTREPRISE

    @property
    def est_administrateur(self):
        return self.role == self.ROLE_ADMIN

    # --- Accès sûr aux profils (créés au besoin, jamais d'erreur) ---
    def obtenir_profil_etudiant(self):
        profil, _ = Etudiant.objects.get_or_create(utilisateur=self)
        return profil

    def obtenir_profil_entreprise(self):
        profil, _ = Entreprise.objects.get_or_create(
            utilisateur=self, defaults={"nom": self.username}
        )
        return profil


class Etudiant(models.Model):
    """Profil d'un étudiant, lié à un compte Utilisateur."""

    utilisateur = models.OneToOneField(
        Utilisateur,
        on_delete=models.CASCADE,
        related_name="profil_etudiant",
    )
    formation = models.CharField(max_length=150, blank=True)
    competences = models.TextField(blank=True)

    def __str__(self):
        return f"Étudiant : {self.utilisateur.username}"


class Entreprise(models.Model):
    """Profil d'une entreprise, lié à un compte Utilisateur."""

    utilisateur = models.OneToOneField(
        Utilisateur,
        on_delete=models.CASCADE,
        related_name="profil_entreprise",
    )
    nom = models.CharField(max_length=150)
    secteur = models.CharField(max_length=30, choices=SECTEUR_CHOICES, default="autre")
    description = models.TextField(blank=True)
    ville = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return self.nom
