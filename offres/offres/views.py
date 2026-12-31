"""Vues de l'application offres."""
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from comptes.decorators import entreprise_requise

from .forms import FiltreOffresForm, OffreForm
from .models import Offre

OFFRES_PAR_PAGE = 6


def liste(request):
    """Liste publique des offres ouvertes, avec recherche et pagination."""
    offres = Offre.objects.ouvertes().select_related("entreprise")

    filtre = FiltreOffresForm(request.GET)
    if filtre.is_valid():
        donnees = filtre.cleaned_data
        if donnees["q"]:
            offres = offres.filter(
                Q(titre__icontains=donnees["q"]) | Q(description__icontains=donnees["q"])
            )
        if donnees["type_offre"]:
            offres = offres.filter(type_offre=donnees["type_offre"])
        if donnees["secteur"]:
            offres = offres.filter(secteur=donnees["secteur"])
        if donnees["localisation"]:
            offres = offres.filter(localisation__icontains=donnees["localisation"])
        if donnees["date_limite_avant"]:
            offres = offres.filter(date_limite__lte=donnees["date_limite_avant"])

    paginator = Paginator(offres, OFFRES_PAR_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))

    # Paramètres de recherche à conserver dans les liens de pagination.
    parametres = request.GET.copy()
    parametres.pop("page", None)

    return render(
        request,
        "offres/liste.html",
        {
            "filtre": filtre,
            "paginator": paginator,
            "page_obj": page_obj,
            "querystring": parametres.urlencode(),
        },
    )


def detail(request, pk):
    """Détail d'une offre.

    Une offre fermée ou masquée n'est visible que par son entreprise, par un
    administrateur, et par les étudiants qui y ont déjà postulé.
    """
    offre = get_object_or_404(Offre.objects.select_related("entreprise"), pk=pk)
    utilisateur = request.user

    est_proprietaire = (
        utilisateur.is_authenticated
        and utilisateur.est_entreprise
        and offre.entreprise.utilisateur_id == utilisateur.pk
    )
    est_admin = utilisateur.is_authenticated and utilisateur.est_administrateur
    deja_postule = (
        utilisateur.is_authenticated
        and utilisateur.est_etudiant
        and offre.candidatures.filter(etudiant__utilisateur=utilisateur).exists()
    )

    if not (offre.est_ouverte() or est_proprietaire or est_admin or deja_postule):
        raise Http404("Offre introuvable.")

    peut_postuler = (
        utilisateur.is_authenticated
        and utilisateur.est_etudiant
        and offre.est_ouverte()
        and not deja_postule
    )
    return render(
        request,
        "offres/detail.html",
        {
            "offre": offre,
            "est_proprietaire": est_proprietaire,
            "deja_postule": deja_postule,
            "peut_postuler": peut_postuler,
        },
    )


@entreprise_requise
def creer(request):
    if request.method == "POST":
        form = OffreForm(request.POST)
        if form.is_valid():
            offre = form.save(commit=False)
            offre.entreprise = request.user.obtenir_profil_entreprise()
            offre.save()
            messages.success(request, "Votre offre a été publiée.")
            return redirect("offres:mes_offres")
    else:
        form = OffreForm()
    return render(
        request, "offres/formulaire.html", {"form": form, "titre_page": "Publier une offre"}
    )


@entreprise_requise
def modifier(request, pk):
    offre = get_object_or_404(
        Offre, pk=pk, entreprise=request.user.obtenir_profil_entreprise()
    )
    if request.method == "POST":
        form = OffreForm(request.POST, instance=offre)
        if form.is_valid():
            form.save()
            messages.success(request, "L'offre a été modifiée.")
            return redirect("offres:mes_offres")
    else:
        form = OffreForm(instance=offre)
    return render(
        request, "offres/formulaire.html", {"form": form, "titre_page": "Modifier l'offre"}
    )


@entreprise_requise
@require_POST
def cloturer(request, pk):
    offre = get_object_or_404(
        Offre, pk=pk, entreprise=request.user.obtenir_profil_entreprise()
    )
    offre.statut = Offre.STATUT_CLOTUREE
    offre.save(update_fields=["statut"])
    messages.success(request, "L'offre a été clôturée.")
    return redirect("offres:mes_offres")


@entreprise_requise
def mes_offres(request):
    offres = (
        Offre.objects.filter(entreprise=request.user.obtenir_profil_entreprise())
        .annotate(nb_candidatures=Count("candidatures"))
        .order_by("-date_publication", "-id")
    )
    return render(request, "offres/mes_offres.html", {"offres": offres})
