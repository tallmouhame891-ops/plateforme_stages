"""Décorateurs qui protègent les vues selon le rôle de l'utilisateur."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import Utilisateur


def role_requis(*roles):
    """Autorise uniquement les utilisateurs connectés dont le rôle figure dans *roles*.

    - visiteur non connecté : redirigé vers la page de connexion ;
    - utilisateur connecté avec un autre rôle : erreur 403 (accès interdit).
    """

    def decorateur(vue):
        @login_required
        @wraps(vue)
        def enveloppe(request, *args, **kwargs):
            if request.user.role not in roles:
                raise PermissionDenied
            return vue(request, *args, **kwargs)

        return enveloppe

    return decorateur


etudiant_requis = role_requis(Utilisateur.ROLE_ETUDIANT)
entreprise_requise = role_requis(Utilisateur.ROLE_ENTREPRISE)
