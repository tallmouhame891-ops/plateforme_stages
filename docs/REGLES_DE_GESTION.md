# Règles de gestion

| N° | Règle | Où elle est appliquée | Test |
|---|---|---|---|
| R1 | Il existe trois rôles : étudiant, entreprise, administrateur. | `Utilisateur.role` | `UtilisateurModeleTests` |
| R2 | L'inscription publique ne permet que les rôles étudiant et entreprise. | `InscriptionForm.ROLE_CHOICES` | `test_role_administrateur_impossible_a_l_inscription` |
| R3 | Un compte et son profil sont créés ensemble (tout ou rien). | `InscriptionForm.save` (transaction) | `test_tout_ou_rien_si_le_profil_ne_peut_pas_etre_cree` |
| R4 | Un super-utilisateur est toujours administrateur. | `Utilisateur.save` | `test_un_super_utilisateur_est_toujours_administrateur` |
| R5 | Une offre appartient à une entreprise ; seule cette entreprise la modifie ou la clôture. | `offres/views.py` (`get_object_or_404(..., entreprise=...)`) | `ModifierOffreTests`, `CloturerOffreTests` |
| R6 | Une offre n'est visible du public que si elle est ouverte et que sa date limite n'est pas dépassée. | `OffreQuerySet.ouvertes`, `detail` | `ListeOffresTests`, `DetailOffreTests` |
| R7 | La date limite d'une offre ne peut pas être dans le passé (à la création ou quand on la change). | `OffreForm.clean_date_limite` | `OffreFormTests` |
| R8 | Seul un étudiant peut postuler, à une offre ouverte, une seule fois par offre. | `postuler` + `UniqueConstraint` | `PostulerTests`, `test_doublon_interdit_par_la_base_de_donnees` |
| R9 | Statuts d'une candidature : soumise (par défaut), en cours d'étude, acceptée, refusée. | `Candidature.STATUT_CHOICES` | `CandidatureModeleTests` |
| R10 | Seule l'entreprise propriétaire de l'offre voit les candidatures reçues et change leur statut. | `candidatures_offre`, `changer_statut` | `CandidaturesOffreTests`, `ChangerStatutTests` |
| R11 | Un étudiant ne voit que ses propres candidatures. | `mes_candidatures` | `test_l_etudiant_ne_voit_que_ses_candidatures` |
| R12 | L'administrateur gère les comptes (activer / désactiver) et modère les offres (masquer / publier). | `comptes/admin.py`, `offres/admin.py` | `AdministrationTests`, `AdministrationOffresTests` |
| R13 | Toute action qui modifie des données passe par POST avec jeton CSRF. | `@require_POST`, `{% csrf_token %}` | `test_protection_csrf`, `test_get_refuse` |
| R14 | Les pages réservées redirigent vers la connexion (visiteur) ou répondent 403 (mauvais rôle). | `comptes/decorators.py` | `DecorateursTests` |
