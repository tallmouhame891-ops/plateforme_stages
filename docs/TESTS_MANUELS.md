# Tests manuels (à faire avant la soutenance)

Préparer : `python manage.py charger_demo` puis `python manage.py runserver`.
Mot de passe de tous les comptes de démo : `Demo2026!pass`.
Faire une **capture d'écran** de chaque point marqué (CAP) pour la documentation.

## A. Visiteur (non connecté)
- [ ] A1. `/` affiche l'accueil et 3 offres au plus. (CAP)
- [ ] A2. `/offres/` affiche la liste. La recherche par mot-clé, type, secteur, lieu, date fonctionne. (CAP)
- [ ] A3. Cliquer sur une offre affiche le détail avec « Connectez-vous… pour postuler ».
- [ ] A4. `/offres/nouvelle/` redirige vers la connexion.
- [ ] A5. `/tableau-de-bord/` redirige vers la connexion.
- [ ] A6. `/admin/` redirige vers la connexion d'administration.

## B. Inscription et connexion
- [ ] B1. Inscription étudiant : compte créé, connecté, redirigé vers l'accueil. (CAP)
- [ ] B2. Inscription entreprise idem.
- [ ] B3. Deux mots de passe différents : message d'erreur, pas de compte.
- [ ] B4. Rôle « administrateur » absent de la liste des rôles.
- [ ] B5. Déconnexion avec le bouton du menu, puis reconnexion.

## C. Étudiant (`etudiant1`)
- [ ] C1. Menu : Offres, Tableau de bord, Mes candidatures, Profil. Pas de « Mes offres ».
- [ ] C2. Profil : modifier formation et compétences, message de succès. (CAP)
- [ ] C3. Postuler à une offre non encore postulée : message de succès, offre dans « Mes candidatures ». (CAP)
- [ ] C4. Revenir sur la même offre : « Vous avez déjà postulé », pas de bouton.
- [ ] C5. Tableau de bord : nombres et répartition par statut corrects. (CAP)
- [ ] C6. `/offres/nouvelle/` répond « 403 Forbidden ».

## D. Entreprise (`entreprise1`)
- [ ] D1. Menu : Offres, Tableau de bord, Mes offres, Profil.
- [ ] D2. Publier une offre : elle apparaît dans « Mes offres » et dans la liste publique. (CAP)
- [ ] D3. Date limite dans le passé : erreur, offre non créée.
- [ ] D4. Modifier une offre : le champ date est prérempli, modification enregistrée.
- [ ] D5. Candidatures d'une offre : liste des étudiants, changer le statut, le voir côté étudiant. (CAP)
- [ ] D6. Clôturer une offre : elle disparaît de la liste publique, plus de candidature possible.
- [ ] D7. Écrire dans l'adresse l'URL de modification d'une offre d'une autre entreprise : « 404 ».

## E. Administrateur (`admin`)
- [ ] E1. Menu avec « Administration ». (CAP)
- [ ] E2. Tableau de bord : nombres de comptes, offres, candidatures, répartitions. (CAP)
- [ ] E3. Administration : désactiver un compte ; ce compte ne peut plus se connecter.
- [ ] E4. Administration : masquer une offre ; elle disparaît de la liste publique. La publier la fait revenir. (CAP)

## F. Tests automatiques
- [ ] F1. `python manage.py test` se termine par `OK`. (CAP)
