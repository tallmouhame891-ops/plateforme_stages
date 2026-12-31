"""Tests de l'application comptes : modèles, inscription, connexion, rôles, tableaux de bord."""
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from candidatures.models import Candidature
from offres.models import Offre

from .decorators import role_requis
from .forms import InscriptionForm
from .models import Entreprise, Etudiant, Utilisateur
from .outils_tests import (
    MDP,
    creer_admin,
    creer_entreprise,
    creer_etudiant,
    creer_offre,
)


def connexion(client, nom):
    assert client.login(username=nom, password=MDP)


def url_connexion_vers(url):
    return f"{reverse('comptes:connexion')}?next={url}"


class UtilisateurModeleTests(TestCase):
    def test_role_par_defaut_etudiant(self):
        utilisateur = Utilisateur.objects.create_user(username="x", password=MDP)
        self.assertEqual(utilisateur.role, Utilisateur.ROLE_ETUDIANT)

    def test_str(self):
        creer_etudiant("etu")
        self.assertEqual(str(Utilisateur.objects.get(username="etu")), "etu (Étudiant)")

    def test_proprietes_de_role(self):
        etu = creer_etudiant("etu").utilisateur
        ent = creer_entreprise("acme").utilisateur
        admin = creer_admin("chef")
        self.assertEqual(
            (etu.est_etudiant, etu.est_entreprise, etu.est_administrateur),
            (True, False, False),
        )
        self.assertEqual(
            (ent.est_etudiant, ent.est_entreprise, ent.est_administrateur),
            (False, True, False),
        )
        self.assertEqual(
            (admin.est_etudiant, admin.est_entreprise, admin.est_administrateur),
            (False, False, True),
        )

    def test_un_super_utilisateur_est_toujours_administrateur(self):
        admin = Utilisateur.objects.create_superuser(username="root", password=MDP)
        self.assertEqual(admin.role, Utilisateur.ROLE_ADMIN)
        # Même si on essaie de changer son rôle ensuite.
        admin.role = Utilisateur.ROLE_ETUDIANT
        admin.save()
        admin.refresh_from_db()
        self.assertEqual(admin.role, Utilisateur.ROLE_ADMIN)

    def test_obtenir_profil_etudiant_cree_le_profil_une_seule_fois(self):
        utilisateur = Utilisateur.objects.create_user(
            username="sans", password=MDP, role=Utilisateur.ROLE_ETUDIANT
        )
        premier = utilisateur.obtenir_profil_etudiant()
        second = utilisateur.obtenir_profil_etudiant()
        self.assertEqual(premier.pk, second.pk)
        self.assertEqual(Etudiant.objects.filter(utilisateur=utilisateur).count(), 1)

    def test_obtenir_profil_entreprise_utilise_le_nom_d_utilisateur(self):
        utilisateur = Utilisateur.objects.create_user(
            username="sans", password=MDP, role=Utilisateur.ROLE_ENTREPRISE
        )
        profil = utilisateur.obtenir_profil_entreprise()
        self.assertEqual(profil.nom, "sans")
        self.assertEqual(str(profil), "sans")
        self.assertEqual(Entreprise.objects.filter(utilisateur=utilisateur).count(), 1)

    def test_str_des_profils(self):
        self.assertEqual(str(creer_etudiant("etu")), "Étudiant : etu")
        self.assertEqual(str(creer_entreprise("acme")), "acme")

    def test_suppression_du_compte_supprime_le_profil(self):
        etudiant = creer_etudiant("etu")
        etudiant.utilisateur.delete()
        self.assertEqual(Etudiant.objects.count(), 0)


class InscriptionTests(TestCase):
    def setUp(self):
        self.url = reverse("comptes:inscription")

    def donnees(self, **extra):
        donnees = {
            "username": "nouveau",
            "email": "nouveau@exemple.sn",
            "role": "etudiant",
            "password1": MDP,
            "password2": MDP,
        }
        donnees.update(extra)
        return donnees

    def test_page_accessible(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Créer un compte")

    def test_inscription_etudiant(self):
        response = self.client.post(self.url, self.donnees())
        self.assertRedirects(response, reverse("comptes:accueil"))
        utilisateur = Utilisateur.objects.get(username="nouveau")
        self.assertEqual(utilisateur.role, Utilisateur.ROLE_ETUDIANT)
        self.assertEqual(utilisateur.email, "nouveau@exemple.sn")
        self.assertTrue(Etudiant.objects.filter(utilisateur=utilisateur).exists())
        self.assertFalse(Entreprise.objects.filter(utilisateur=utilisateur).exists())
        self.assertFalse(utilisateur.is_staff)
        self.assertFalse(utilisateur.is_superuser)

    def test_inscription_entreprise(self):
        self.client.post(self.url, self.donnees(username="societe", role="entreprise"))
        utilisateur = Utilisateur.objects.get(username="societe")
        self.assertEqual(utilisateur.role, Utilisateur.ROLE_ENTREPRISE)
        self.assertEqual(utilisateur.profil_entreprise.nom, "societe")
        self.assertFalse(Etudiant.objects.filter(utilisateur=utilisateur).exists())

    def test_l_utilisateur_est_connecte_apres_inscription(self):
        self.client.post(self.url, self.donnees())
        self.assertIn("_auth_user_id", self.client.session)

    def test_role_administrateur_impossible_a_l_inscription(self):
        response = self.client.post(self.url, self.donnees(role="admin"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("role", response.context["form"].errors)
        self.assertFalse(Utilisateur.objects.filter(username="nouveau").exists())

    def test_champs_de_privilege_ignores(self):
        self.client.post(self.url, self.donnees(is_staff="on", is_superuser="on"))
        utilisateur = Utilisateur.objects.get(username="nouveau")
        self.assertFalse(utilisateur.is_staff)
        self.assertFalse(utilisateur.is_superuser)

    def test_mots_de_passe_differents(self):
        response = self.client.post(self.url, self.donnees(password2="Autre2026!xyz"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("password2", response.context["form"].errors)
        self.assertEqual(Utilisateur.objects.count(), 0)

    def test_mot_de_passe_trop_simple(self):
        response = self.client.post(
            self.url, self.donnees(password1="12345678", password2="12345678")
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Utilisateur.objects.count(), 0)

    def test_email_obligatoire(self):
        response = self.client.post(self.url, self.donnees(email=""))
        self.assertIn("email", response.context["form"].errors)
        self.assertEqual(Utilisateur.objects.count(), 0)

    def test_email_invalide(self):
        response = self.client.post(self.url, self.donnees(email="pas-un-email"))
        self.assertIn("email", response.context["form"].errors)

    def test_nom_d_utilisateur_deja_pris(self):
        creer_etudiant("nouveau")
        response = self.client.post(self.url, self.donnees())
        self.assertEqual(response.status_code, 200)
        self.assertIn("username", response.context["form"].errors)
        self.assertEqual(Utilisateur.objects.filter(username="nouveau").count(), 1)

    def test_role_obligatoire(self):
        donnees = self.donnees()
        del donnees["role"]
        response = self.client.post(self.url, donnees)
        self.assertIn("role", response.context["form"].errors)

    def test_tout_ou_rien_si_le_profil_ne_peut_pas_etre_cree(self):
        form = InscriptionForm(data=self.donnees(role="entreprise"))
        self.assertTrue(form.is_valid())
        with patch.object(Entreprise.objects, "create", side_effect=RuntimeError("panne")):
            with self.assertRaises(RuntimeError):
                form.save()
        self.assertFalse(Utilisateur.objects.filter(username="nouveau").exists())


class ConnexionTests(TestCase):
    def setUp(self):
        creer_etudiant("etu")
        self.url = reverse("comptes:connexion")

    def test_page_accessible(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_connexion_reussie(self):
        response = self.client.post(self.url, {"username": "etu", "password": MDP})
        self.assertRedirects(response, reverse("comptes:accueil"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_mauvais_mot_de_passe(self):
        response = self.client.post(self.url, {"username": "etu", "password": "faux"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_compte_inconnu(self):
        response = self.client.post(self.url, {"username": "fantome", "password": MDP})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_compte_desactive_refuse(self):
        Utilisateur.objects.filter(username="etu").update(is_active=False)
        response = self.client.post(self.url, {"username": "etu", "password": MDP})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_redirection_vers_la_page_demandee(self):
        cible = reverse("candidatures:mes_candidatures")
        response = self.client.post(
            f"{self.url}?next={cible}", {"username": "etu", "password": MDP}
        )
        self.assertRedirects(response, cible)

    def test_deconnexion_par_post(self):
        connexion(self.client, "etu")
        response = self.client.post(reverse("comptes:deconnexion"))
        self.assertRedirects(response, reverse("comptes:accueil"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_deconnexion_par_get_refusee(self):
        connexion(self.client, "etu")
        response = self.client.get(reverse("comptes:deconnexion"))
        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)


class AccueilTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        self.url = reverse("comptes:accueil")

    def test_accueil_visiteur(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("comptes:inscription"))
        self.assertContains(response, reverse("comptes:connexion"))
        self.assertContains(response, "Aucune offre publiée")

    def test_trois_dernieres_offres_ouvertes_seulement(self):
        for i in range(4):
            creer_offre(self.entreprise, titre=f"Ouverte {i}")
        creer_offre(self.entreprise, titre="Fermee", statut=Offre.STATUT_CLOTUREE)
        creer_offre(
            self.entreprise, titre="Expiree", date_limite=timezone.localdate() - timedelta(days=1)
        )
        offres = list(self.client.get(self.url).context["dernieres_offres"])
        self.assertEqual(len(offres), 3)
        self.assertTrue(all(o.titre.startswith("Ouverte") for o in offres))

    def test_menu_selon_le_role(self):
        mes_candidatures = reverse("candidatures:mes_candidatures")
        mes_offres = reverse("offres:mes_offres")
        admin_index = reverse("admin:index")

        creer_etudiant("etu")
        connexion(self.client, "etu")
        page = self.client.get(self.url)
        self.assertContains(page, mes_candidatures)
        self.assertNotContains(page, mes_offres)
        self.assertNotContains(page, admin_index)
        self.client.logout()

        connexion(self.client, "acme")
        page = self.client.get(self.url)
        self.assertContains(page, mes_offres)
        self.assertNotContains(page, mes_candidatures)
        self.client.logout()

        creer_admin("chef")
        connexion(self.client, "chef")
        page = self.client.get(self.url)
        self.assertContains(page, admin_index)
        self.assertNotContains(page, mes_offres)
        self.assertNotContains(page, mes_candidatures)


class TableauDeBordTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        self.autre_entreprise = creer_entreprise("autre")
        self.etudiant = creer_etudiant("etu")
        self.url = reverse("comptes:tableau_de_bord")

    def test_visiteur_redirige(self):
        self.assertRedirects(self.client.get(self.url), url_connexion_vers(self.url))

    def test_etudiant(self):
        o1 = creer_offre(self.entreprise, titre="O1")
        o2 = creer_offre(self.autre_entreprise, titre="O2")
        Candidature.objects.create(etudiant=self.etudiant, offre=o1)
        Candidature.objects.create(
            etudiant=self.etudiant, offre=o2, statut=Candidature.STATUT_ACCEPTEE
        )
        Candidature.objects.create(etudiant=creer_etudiant("etu2"), offre=o1)
        connexion(self.client, "etu")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(dict(response.context["cartes"]), {"Candidatures déposées": 2})
        titre, lignes = response.context["repartitions"][0]
        self.assertEqual(titre, "Mes candidatures par statut")
        self.assertEqual(
            dict(lignes),
            {"Soumise": 1, "En cours d'étude": 0, "Acceptée": 1, "Refusée": 0},
        )

    def test_entreprise(self):
        o1 = creer_offre(self.entreprise, titre="O1")
        creer_offre(self.entreprise, titre="O2", statut=Offre.STATUT_CLOTUREE)
        o3 = creer_offre(self.autre_entreprise, titre="O3")
        Candidature.objects.create(etudiant=self.etudiant, offre=o1)
        Candidature.objects.create(etudiant=self.etudiant, offre=o3)
        connexion(self.client, "acme")
        response = self.client.get(self.url)
        self.assertEqual(
            dict(response.context["cartes"]),
            {"Offres publiées": 2, "Candidatures reçues": 1},
        )
        repartitions = dict(response.context["repartitions"])
        self.assertEqual(
            dict(repartitions["Offres par statut"]),
            {"Ouverte": 1, "Clôturée": 1, "Masquée par l'administrateur": 0},
        )
        self.assertEqual(dict(repartitions["Candidatures par statut"])["Soumise"], 1)

    def test_entreprise_sans_donnees(self):
        connexion(self.client, "acme")
        response = self.client.get(self.url)
        self.assertEqual(
            dict(response.context["cartes"]),
            {"Offres publiées": 0, "Candidatures reçues": 0},
        )

    def test_administrateur(self):
        offre = creer_offre(self.entreprise)
        Candidature.objects.create(etudiant=self.etudiant, offre=offre)
        creer_admin("chef")
        connexion(self.client, "chef")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        # Comptes : acme, autre, etu, chef.
        self.assertEqual(
            dict(response.context["cartes"]),
            {"Comptes": 4, "Offres": 1, "Candidatures": 1},
        )
        repartitions = dict(response.context["repartitions"])
        self.assertEqual(
            dict(repartitions["Comptes par rôle"]),
            {"Étudiant": 1, "Entreprise": 2, "Administrateur": 1},
        )
        self.assertContains(response, reverse("admin:index"))

    def test_boutons_selon_le_role(self):
        connexion(self.client, "etu")
        self.assertContains(self.client.get(self.url), reverse("candidatures:mes_candidatures"))
        self.client.logout()
        connexion(self.client, "acme")
        self.assertContains(self.client.get(self.url), reverse("offres:creer"))


class ProfilTests(TestCase):
    def setUp(self):
        self.etudiant = creer_etudiant("etu")
        self.entreprise = creer_entreprise("acme")
        self.url = reverse("comptes:profil")

    def test_visiteur_redirige(self):
        self.assertRedirects(self.client.get(self.url), url_connexion_vers(self.url))

    def test_etudiant_modifie_son_profil(self):
        connexion(self.client, "etu")
        self.assertEqual(self.client.get(self.url).status_code, 200)
        response = self.client.post(
            self.url, {"formation": "Licence 3 IG", "competences": "Python, Django"}
        )
        self.assertRedirects(response, self.url)
        self.etudiant.refresh_from_db()
        self.assertEqual(self.etudiant.formation, "Licence 3 IG")
        self.assertEqual(self.etudiant.competences, "Python, Django")

    def test_entreprise_modifie_son_profil(self):
        connexion(self.client, "acme")
        response = self.client.post(
            self.url,
            {"nom": "ACME SARL", "secteur": "finance", "description": "Banque", "ville": "Thiès"},
        )
        self.assertRedirects(response, self.url)
        self.entreprise.refresh_from_db()
        self.assertEqual(self.entreprise.nom, "ACME SARL")
        self.assertEqual(self.entreprise.secteur, "finance")
        self.assertEqual(self.entreprise.ville, "Thiès")

    def test_nom_d_entreprise_obligatoire(self):
        connexion(self.client, "acme")
        response = self.client.post(
            self.url, {"nom": "", "secteur": "finance", "description": "", "ville": ""}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("nom", response.context["form"].errors)
        self.entreprise.refresh_from_db()
        self.assertEqual(self.entreprise.nom, "acme")

    def test_secteur_inconnu_refuse(self):
        connexion(self.client, "acme")
        response = self.client.post(
            self.url, {"nom": "X", "secteur": "magie", "description": "", "ville": ""}
        )
        self.assertIn("secteur", response.context["form"].errors)

    def test_administrateur_redirige_vers_le_tableau_de_bord(self):
        creer_admin("chef")
        connexion(self.client, "chef")
        self.assertRedirects(self.client.get(self.url), reverse("comptes:tableau_de_bord"))

    def test_un_utilisateur_ne_modifie_que_son_propre_profil(self):
        autre = creer_etudiant("etu2", formation="Autre formation")
        connexion(self.client, "etu")
        self.client.post(self.url, {"formation": "Modifiee", "competences": ""})
        autre.refresh_from_db()
        self.assertEqual(autre.formation, "Autre formation")


class DecorateursTests(TestCase):
    def setUp(self):
        @role_requis(Utilisateur.ROLE_ADMIN)
        def vue(request):
            return HttpResponse("ok")

        self.vue = vue
        self.fabrique = RequestFactory()

    def requete(self, utilisateur):
        requete = self.fabrique.get("/test/")
        requete.user = utilisateur
        return requete

    def test_visiteur_redirige_vers_la_connexion(self):
        reponse = self.vue(self.requete(AnonymousUser()))
        self.assertEqual(reponse.status_code, 302)
        self.assertIn(reverse("comptes:connexion"), reponse["Location"])

    def test_mauvais_role_leve_permission_denied(self):
        with self.assertRaises(PermissionDenied):
            self.vue(self.requete(creer_etudiant("etu").utilisateur))

    def test_bon_role_passe(self):
        reponse = self.vue(self.requete(creer_admin("chef")))
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.content, b"ok")


class AdministrationTests(TestCase):
    def setUp(self):
        creer_etudiant("etu")
        creer_entreprise("acme")
        self.admin = creer_admin("chef")

    def test_l_administrateur_accede_au_site_d_administration(self):
        connexion(self.client, "chef")
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)

    def test_etudiant_entreprise_et_visiteur_n_accedent_pas_a_l_administration(self):
        url = reverse("admin:index")
        for nom in (None, "etu", "acme"):
            with self.subTest(compte=nom):
                self.client.logout()
                if nom:
                    connexion(self.client, nom)
                reponse = self.client.get(url)
                self.assertEqual(reponse.status_code, 302)
                self.assertIn("/admin/login/", reponse["Location"])

    def test_actions_activer_et_desactiver_des_comptes(self):
        connexion(self.client, "chef")
        url = reverse("admin:comptes_utilisateur_changelist")
        etu = Utilisateur.objects.get(username="etu")
        selection = [etu.pk, self.admin.pk]

        self.client.post(
            url, {"action": "desactiver_comptes", "_selected_action": selection}
        )
        etu.refresh_from_db()
        self.admin.refresh_from_db()
        self.assertFalse(etu.is_active)
        self.assertTrue(self.admin.is_active)  # on ne se désactive jamais soi-même

        self.client.post(url, {"action": "activer_comptes", "_selected_action": selection})
        etu.refresh_from_db()
        self.assertTrue(etu.is_active)

    def test_listes_admin_accessibles(self):
        connexion(self.client, "chef")
        for nom in (
            "admin:comptes_utilisateur_changelist",
            "admin:comptes_etudiant_changelist",
            "admin:comptes_entreprise_changelist",
            "admin:offres_offre_changelist",
            "admin:candidatures_candidature_changelist",
        ):
            with self.subTest(page=nom):
                self.assertEqual(self.client.get(reverse(nom)).status_code, 200)


class ChargerDemoTests(TestCase):
    def lancer(self):
        sortie = StringIO()
        call_command("charger_demo", stdout=sortie)
        return sortie.getvalue()

    def test_cree_les_donnees_sans_doublon(self):
        sortie = self.lancer()
        self.assertIn("Données de démonstration prêtes", sortie)
        attendu = (5, 2, 2, 4, 4)

        def compteurs():
            return (
                Utilisateur.objects.count(),
                Etudiant.objects.count(),
                Entreprise.objects.count(),
                Offre.objects.count(),
                Candidature.objects.count(),
            )

        self.assertEqual(compteurs(), attendu)
        self.lancer()  # relancer ne crée aucun doublon
        self.assertEqual(compteurs(), attendu)

    def test_les_comptes_de_demo_peuvent_se_connecter(self):
        self.lancer()
        for nom in ("admin", "etudiant1", "entreprise1"):
            with self.subTest(compte=nom):
                self.assertTrue(self.client.login(username=nom, password="Demo2026!pass"))
        self.assertTrue(Utilisateur.objects.get(username="admin").is_superuser)
        self.assertEqual(Utilisateur.objects.get(username="admin").role, Utilisateur.ROLE_ADMIN)
