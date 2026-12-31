"""Vues de l'application comptes : accueil, inscription, profil, tableaux de bord."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import redirect, render

from candidatures.models import Candidature
from offres.models import Offre

from .forms import InscriptionForm, ProfilEntrepriseForm, ProfilEtudiantForm
from .models import Utilisateur


# Les 5 membres du groupe, affichés dans le bandeau de la page d'accueil.
# Pour mettre une vraie photo : copier l'image dans comptes/static/comptes/equipe/
# avec le nom indiqué ci-dessous (membre1.jpg, membre2.jpg, ...). Sans photo, l'initiale s'affiche.
EQUIPE = [
    {"nom": "Mouhamed Tall", "role": "Chef de projet", "photo": "comptes/equipe/membre1.jpg"},
    {"nom": "Yacin Gaye", "role": "Développement", "photo": "comptes/equipe/membre2.jpg"},
    {"nom": "Aida Lo", "role": "Base de données", "photo": "comptes/equipe/membre3.jpg"},
    {"nom": "Mouhamed Nianga sall", "role": "Conception UML", "photo": "comptes/equipe/membre4.jpg"},
    {"nom": "Mame Diarra Diop", "role": "Tests et documentation", "photo": "comptes/equipe/membre5.jpg"},
]


def accueil(request):
    dernieres_offres = Offre.objects.ouvertes().select_related("entreprise")[:3]
    equipe = [dict(membre, initiale=membre["nom"][:1].upper()) for membre in EQUIPE]
    return render(
        request,
        "comptes/accueil.html",
        {"dernieres_offres": dernieres_offres, "equipe": equipe},
    )


def inscription(request):
    if request.method == "POST":
        form = InscriptionForm(request.POST)
        if form.is_valid():
            utilisateur = form.save()
            login(request, utilisateur)
            return redirect("comptes:accueil")
    else:
        form = InscriptionForm()
    return render(request, "comptes/inscription.html", {"form": form})


def _repartition(queryset, champ, choix):
    """Compte les objets par valeur d'un champ, dans l'ordre des choix proposés.

    Retourne une liste de couples (libellé, nombre), y compris pour les valeurs à zéro.
    """
    lignes = queryset.order_by().values(champ).annotate(n=Count("id"))
    nombres = {ligne[champ]: ligne["n"] for ligne in lignes}
    return [(libelle, nombres.get(valeur, 0)) for valeur, libelle in choix]


@login_required
def tableau_de_bord(request):
    """Tableau de bord différent selon le rôle : étudiant, entreprise, administrateur."""
    utilisateur = request.user

    if utilisateur.est_etudiant:
        candidatures = Candidature.objects.filter(
            etudiant=utilisateur.obtenir_profil_etudiant()
        )
        cartes = [("Candidatures déposées", candidatures.count())]
        repartitions = [
            (
                "Mes candidatures par statut",
                _repartition(candidatures, "statut", Candidature.STATUT_CHOICES),
            )
        ]
    elif utilisateur.est_entreprise:
        entreprise = utilisateur.obtenir_profil_entreprise()
        offres = Offre.objects.filter(entreprise=entreprise)
        candidatures = Candidature.objects.filter(offre__entreprise=entreprise)
        cartes = [
            ("Offres publiées", offres.count()),
            ("Candidatures reçues", candidatures.count()),
        ]
        repartitions = [
            ("Offres par statut", _repartition(offres, "statut", Offre.STATUT_CHOICES)),
            (
                "Candidatures par statut",
                _repartition(candidatures, "statut", Candidature.STATUT_CHOICES),
            ),
        ]
    else:
        tous_les_comptes = Utilisateur.objects.all()
        cartes = [
            ("Comptes", tous_les_comptes.count()),
            ("Offres", Offre.objects.count()),
            ("Candidatures", Candidature.objects.count()),
        ]
        repartitions = [
            (
                "Comptes par rôle",
                _repartition(tous_les_comptes, "role", Utilisateur.ROLE_CHOICES),
            ),
            (
                "Offres par statut",
                _repartition(Offre.objects.all(), "statut", Offre.STATUT_CHOICES),
            ),
            (
                "Candidatures par statut",
                _repartition(
                    Candidature.objects.all(), "statut", Candidature.STATUT_CHOICES
                ),
            ),
        ]

    return render(
        request,
        "comptes/tableau_bord.html",
        {"cartes": cartes, "repartitions": repartitions},
    )


@login_required
def profil(request):
    """Modification du profil (étudiant ou entreprise). L'administrateur n'a pas de profil."""
    utilisateur = request.user
    if utilisateur.est_etudiant:
        formulaire = ProfilEtudiantForm
        instance = utilisateur.obtenir_profil_etudiant()
    elif utilisateur.est_entreprise:
        formulaire = ProfilEntrepriseForm
        instance = utilisateur.obtenir_profil_entreprise()
    else:
        return redirect("comptes:tableau_de_bord")

    form = formulaire(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Votre profil a été mis à jour.")
        return redirect("comptes:profil")
    return render(request, "comptes/profil.html", {"form": form})
