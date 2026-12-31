# Diagramme de classes UML

À coller dans https://mermaid.live pour obtenir une image (PNG/SVG) à mettre dans le rapport.

```mermaid
classDiagram
    class AbstractUser {
        username
        password
        email
        is_active
        is_staff
        is_superuser
    }
    class Utilisateur {
        role
        est_etudiant()
        est_entreprise()
        est_administrateur()
        obtenir_profil_etudiant()
        obtenir_profil_entreprise()
    }
    class Etudiant {
        formation
        competences
    }
    class Entreprise {
        nom
        secteur
        description
        ville
    }
    class Offre {
        titre
        description
        type_offre
        secteur
        localisation
        date_publication
        date_limite
        statut
        est_ouverte()
    }
    class Candidature {
        message
        date_candidature
        statut
    }

    AbstractUser <|-- Utilisateur : hérite
    Utilisateur "1" -- "0..1" Etudiant : profil
    Utilisateur "1" -- "0..1" Entreprise : profil
    Entreprise "1" --> "0..*" Offre : publie
    Etudiant "1" --> "0..*" Candidature : dépose
    Offre "1" --> "0..*" Candidature : reçoit
```

## Justification des choix

**Héritage.** `Utilisateur` hérite de `AbstractUser` (fourni par Django) : on récupère gratuitement
l'authentification, le hachage des mots de passe et les permissions, et on ajoute seulement le champ `role`.
Toutes les classes du modèle héritent aussi de `models.Model`, ce qui leur donne l'accès à la base de données.

**Un seul compte de connexion, des profils séparés.** Étudiants, entreprises et administrateurs se connectent
de la même façon : c'est le rôle de `Utilisateur`. Les données propres à chaque type sont dans un profil relié
par un lien un-à-un (`Etudiant`, `Entreprise`). Ainsi une entreprise n'a pas de champ « formation » vide et un
étudiant n'a pas de champ « secteur » vide. L'administrateur n'a pas de profil : il n'en a pas besoin.

**Pourquoi pas trois classes qui héritent d'Utilisateur ?** L'héritage entre tables rend les requêtes plus
lourdes et complique l'authentification. La composition (un profil lié) est plus simple et suffit ici.

**Associations et cardinalités.**
- Une entreprise publie plusieurs offres ; une offre appartient à une seule entreprise.
- Un étudiant dépose plusieurs candidatures ; une offre en reçoit plusieurs.
- `Candidature` est la classe d'association entre `Etudiant` et `Offre` : elle porte ses propres données
  (statut, date, message) et une contrainte d'unicité (un étudiant ne postule qu'une fois à la même offre).

**Comportement dans les classes.** Les règles proches des données sont dans les modèles
(`Offre.est_ouverte()`, `Utilisateur.est_etudiant`, `OffreQuerySet.ouvertes()`), pour ne pas les répéter dans
les vues.
