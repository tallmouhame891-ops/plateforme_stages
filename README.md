# Plateforme de gestion des stages et des offres d'emploi

Projet du cours **Programmation orientée objet (Python / Django)** — L3 Informatique de Gestion, 2025-2026.
Enseignant : Dr Maty SENE.

Une application web qui met en relation des **étudiants**, des **entreprises** et un **administrateur** :
les entreprises publient des offres de stage ou d'emploi, les étudiants postulent, l'entreprise suit les
candidatures, l'administrateur modère la plateforme.

## Fonctionnalités

| Rôle | Ce qu'il peut faire |
|---|---|
| Visiteur | Voir l'accueil, chercher et consulter les offres ouvertes, s'inscrire, se connecter |
| Étudiant | Modifier son profil, postuler (une seule fois par offre), suivre le statut de ses candidatures, tableau de bord |
| Entreprise | Modifier son profil, publier / modifier / clôturer ses offres, voir les candidatures reçues et changer leur statut, tableau de bord |
| Administrateur | Gérer les comptes (activer / désactiver), modérer les offres (masquer / publier), statistiques simples |

Recherche des offres par mot-clé, type, secteur, lieu et date limite, avec pagination.
Statuts d'une candidature : *soumise*, *en cours d'étude*, *acceptée*, *refusée*.

## Technologies

Python, Django 5.2, SQLite, Bootstrap 5 (CDN). Aucune autre bibliothèque.

## Installation (Windows, Invite de commandes)

```bat
cd C:\Users\HP\plateforme_stages
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py charger_demo
python manage.py runserver
```

Ouvrir ensuite http://127.0.0.1:8000/

## Comptes de démonstration

Créés par `python manage.py charger_demo` (mot de passe commun : `Demo2026!pass`).

| Rôle | Nom d'utilisateur |
|---|---|
| Administrateur | `admin` |
| Étudiants | `etudiant1`, `etudiant2` |
| Entreprises | `entreprise1`, `entreprise2` |

## Lancer les tests

```bat
python manage.py test
```

Les tests couvrent les modèles, les formulaires, les vues, les droits d'accès par rôle, la protection CSRF,
les doublons de candidature, les filtres, la pagination et l'administration.

## Organisation du code

```
config/        paramètres et urls principales
comptes/       Utilisateur (hérite de AbstractUser), profils Etudiant / Entreprise, inscription,
               profil, tableaux de bord, décorateurs de rôle, commande charger_demo
offres/        Offre, recherche, pagination, publication / modification / clôture
candidatures/  Candidature, postuler, suivi, changement de statut
docs/          UML, règles de gestion, tests manuels, plan de soutenance
```

Chaque application contient `models.py`, `views.py`, `urls.py`, `admin.py`, `tests.py` et ses templates
(`templates/<application>/`). Les gabarits héritent de `comptes/templates/comptes/base.html`.

## Documentation

- [Diagramme UML et justification](docs/UML.md)
- [Règles de gestion](docs/REGLES_DE_GESTION.md)
- [Tests manuels (à cocher, avec captures d'écran)](docs/TESTS_MANUELS.md)
- [Plan de soutenance](docs/SOUTENANCE.md)

## Sécurité

Mots de passe hachés par Django, protection CSRF sur tous les formulaires, actions de modification
uniquement en POST, accès contrôlé par rôle (redirection vers la connexion ou erreur 403), un
administrateur ne peut pas être créé par l'inscription publique.
