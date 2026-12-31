"""Modèle de l'application candidatures : un étudiant postule à une offre."""
from django.db import models


class Candidature(models.Model):
    STATUT_SOUMISE = "soumise"
    STATUT_EN_COURS = "en_cours"
    STATUT_ACCEPTEE = "acceptee"
    STATUT_REFUSEE = "refusee"
    STATUT_CHOICES = [
        (STATUT_SOUMISE, "Soumise"),
        (STATUT_EN_COURS, "En cours d'étude"),
        (STATUT_ACCEPTEE, "Acceptée"),
        (STATUT_REFUSEE, "Refusée"),
    ]

    etudiant = models.ForeignKey(
        "comptes.Etudiant",
        on_delete=models.CASCADE,
        related_name="candidatures",
    )
    offre = models.ForeignKey(
        "offres.Offre",
        on_delete=models.CASCADE,
        related_name="candidatures",
    )
    message = models.TextField(blank=True)
    date_candidature = models.DateTimeField(auto_now_add=True)
    statut = models.CharField(
        max_length=10, choices=STATUT_CHOICES, default=STATUT_SOUMISE
    )

    class Meta:
        ordering = ["-date_candidature", "-id"]
        constraints = [
            # Règle R8 : un étudiant ne peut postuler qu'une seule fois à une offre.
            models.UniqueConstraint(
                fields=["etudiant", "offre"], name="candidature_unique_par_offre"
            )
        ]

    def __str__(self):
        return f"{self.etudiant.utilisateur.username} -> {self.offre.titre}"
