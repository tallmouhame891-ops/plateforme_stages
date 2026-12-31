# Plan de soutenance (10 à 15 minutes)

| Minutes | Contenu | Ce qu'on montre |
|---|---|---|
| 0-1 | Présentation du projet et du besoin | Titre, objectif |
| 1-3 | Conception : diagramme UML, héritage, associations | `docs/UML.md` (image) |
| 3-5 | Architecture Django : 3 applications, MVT, templates qui héritent de `base.html` | Arborescence |
| 5-10 | Démonstration : visiteur → inscription → entreprise publie → étudiant postule → entreprise accepte → admin modère | Site avec `charger_demo` |
| 10-12 | Sécurité : rôles, CSRF, POST seulement, 403/404 | Test d'une URL interdite |
| 12-14 | Qualité : tests automatiques, règles de gestion | `python manage.py test` → OK |
| 14-15 | Limites et améliorations possibles | Envoi d'e-mails, CV en PDF, export PDF, déploiement |

## Questions probables et idées de réponse

- **Pourquoi `AbstractUser` ?** Pour réutiliser l'authentification de Django et ajouter seulement le rôle.
- **Pourquoi des profils séparés ?** Chaque type d'utilisateur a des données différentes ; pas de champs vides.
- **Comment empêchez-vous un étudiant de modifier une offre ?** Décorateur de rôle (403) + recherche de
  l'offre filtrée par entreprise (404 pour l'offre d'un autre).
- **Comment évitez-vous les doublons de candidature ?** Contrainte d'unicité en base + vérification dans la vue.
- **À quoi sert `@require_POST` ?** Une action qui modifie les données ne doit pas pouvoir se déclencher par un simple lien.
- **Qu'est-ce que CSRF ?** Une attaque qui force le navigateur à envoyer une requête ; Django la bloque avec un jeton.
- **Pourquoi `transaction.atomic` à l'inscription ?** Pour ne jamais avoir un compte sans son profil.
