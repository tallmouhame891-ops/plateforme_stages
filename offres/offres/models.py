"""Modèle de l'application offres : une offre de stage ou d'emploi."""
from django.db import models
from django.utils import timezone

from comptes.models import SECTEUR_CHOICES


class OffreQuerySet(models.QuerySet):
    def ouvertes(self):
        """Offres visibles du public : publiées et dont la date limite n'est pas dépassée."""
        return self.filter(
            statut=Offre.STATUT_OUVERTE, date_limite__gte=timezone.localdate()
        )


class Offre(models.Model):
    """Offre publiée par une entreprise (stage ou emploi)."""

    TYPE_STAGE = "stage"
    TYPE_EMPLOI = "emploi"
    TYPE_CHOICES = [
        (TYPE_STAGE, "Stage"),
        (TYPE_EMPLOI, "Emploi"),
    ]

    STATUT_OUVERTE = "ouverte"
    STATUT_CLOTUREE = "cloturee"
    STATUT_MASQUEE = "masquee"
    STATUT_CHOICES = [
        (STATUT_OUVERTE, "Ouverte"),
        (STATUT_CLOTUREE, "Clôturée"),
        (STATUT_MASQUEE, "Masquée par l'administrateur"),
    ]

    entreprise = models.ForeignKey(
        "comptes.Entreprise",
        on_delete=models.CASCADE,
        related_name="offres",
    )
    titre = models.CharField(max_length=200)
    description = models.TextField()
    type_offre = models.CharField(
        max_length=10, choices=TYPE_CHOICES, default=TYPE_STAGE, verbose_name="type"
    )
    secteur = models.CharField(max_length=30, choices=SECTEUR_CHOICES, default="autre")
    localisation = models.CharField(max_length=100)
    date_publication = models.DateTimeField(auto_now_add=True)
    date_limite = models.DateField(verbose_name="date limite")
    statut = models.CharField(
        max_length=10, choices=STATUT_CHOICES, default=STATUT_OUVERTE
    )

    objects = OffreQuerySet.as_manager()

    class Meta:
        ordering = ["-date_publication", "-id"]

    def __str__(self):
        return f"{self.titre} ({self.entreprise.nom})"

    def est_ouverte(self):
        """Vrai si l'offre est publiée et que sa date limite n'est pas dépassée."""
        return (
            self.statut == self.STATUT_OUVERTE
            and self.date_limite >= timezone.localdate()
        )
