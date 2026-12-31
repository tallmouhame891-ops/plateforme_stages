"""Vues de l'application candidatures."""
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from comptes.decorators import entreprise_requise, etudiant_requis
from offres.models import Offre

from .models import Candidature


@etudiant_requis
@require_POST
def postuler(request, offre_id):
    """Un étudiant postule à une offre ouverte (une seule fois par offre)."""
    offre = get_object_or_404(Offre, pk=offre_id)

    if not offre.est_ouverte():
        messages.error(request, "Cette offre n'est plus ouverte aux candidatures.")
        return redirect("offres:liste")

    etudiant = request.user.obtenir_profil_etudiant()
    message = request.POST.get("message", "").strip()
    try:
        with transaction.atomic():
            candidature, creee = Candidature.objects.get_or_create(
                etudiant=etudiant, offre=offre, defaults={"message": message}
            )
    except IntegrityError:
        creee = False

    if creee:
        messages.success(request, "Votre candidature a bien été envoyée.")
    else:
        messages.warning(request, "Vous avez déjà postulé à cette offre.")
    return redirect("candidatures:mes_candidatures")


@etudiant_requis
def mes_candidatures(request):
    candidatures = Candidature.objects.filter(
        etudiant=request.user.obtenir_profil_etudiant()
    ).select_related("offre__entreprise")
    return render(request, "candidatures/mes_candidatures.html", {"candidatures": candidatures})


@entreprise_requise
def candidatures_offre(request, offre_id):
    """Candidatures reçues pour une offre de l'entreprise connectée."""
    offre = get_object_or_404(
        Offre, pk=offre_id, entreprise=request.user.obtenir_profil_entreprise()
    )
    candidatures = offre.candidatures.select_related("etudiant__utilisateur")
    return render(
        request,
        "candidatures/candidatures_offre.html",
        {
            "offre": offre,
            "candidatures": candidatures,
            "statuts": Candidature.STATUT_CHOICES,
        },
    )


@entreprise_requise
@require_POST
def changer_statut(request, pk):
    """L'entreprise change le statut d'une candidature reçue pour l'une de ses offres."""
    candidature = get_object_or_404(
        Candidature,
        pk=pk,
        offre__entreprise=request.user.obtenir_profil_entreprise(),
    )
    nouveau_statut = request.POST.get("statut", "")
    if nouveau_statut in dict(Candidature.STATUT_CHOICES):
        candidature.statut = nouveau_statut
        candidature.save(update_fields=["statut"])
        messages.success(request, "Le statut de la candidature a été mis à jour.")
    else:
        messages.error(request, "Statut invalide.")
    return redirect("candidatures:candidatures_offre", offre_id=candidature.offre_id)
