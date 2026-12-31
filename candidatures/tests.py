"""Tests de l'application candidatures."""
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from comptes.outils_tests import (
    MDP,
    creer_admin,
    creer_entreprise,
    creer_etudiant,
    creer_offre,
)
from offres.models import Offre

from .models import Candidature


def connexion(client, nom):
    assert client.login(username=nom, password=MDP)


def url_connexion_vers(url):
    return f"{reverse('comptes:connexion')}?next={url}"


class CandidatureModeleTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        self.etudiant = creer_etudiant("etu")
        self.offre = creer_offre(self.entreprise, titre="Stage web")

    def test_valeurs_par_defaut_et_str(self):
        candidature = Candidature.objects.create(etudiant=self.etudiant, offre=self.offre)
        self.assertEqual(candidature.statut, Candidature.STATUT_SOUMISE)
        self.assertEqual(candidature.message, "")
        self.assertIsNotNone(candidature.date_candidature)
        self.assertEqual(str(candidature), "etu -> Stage web")

    def test_doublon_interdit_par_la_base_de_donnees(self):
        Candidature.objects.create(etudiant=self.etudiant, offre=self.offre)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Candidature.objects.create(etudiant=self.etudiant, offre=self.offre)
        self.assertEqual(Candidature.objects.count(), 1)

    def test_meme_etudiant_peut_postuler_a_deux_offres_differentes(self):
        autre_offre = creer_offre(self.entreprise, titre="Autre")
        Candidature.objects.create(etudiant=self.etudiant, offre=self.offre)
        Candidature.objects.create(etudiant=self.etudiant, offre=autre_offre)
        self.assertEqual(Candidature.objects.count(), 2)

    def test_deux_etudiants_peuvent_postuler_a_la_meme_offre(self):
        Candidature.objects.create(etudiant=self.etudiant, offre=self.offre)
        Candidature.objects.create(etudiant=creer_etudiant("etu2"), offre=self.offre)
        self.assertEqual(self.offre.candidatures.count(), 2)

    def test_suppression_de_l_offre_supprime_les_candidatures(self):
        Candidature.objects.create(etudiant=self.etudiant, offre=self.offre)
        self.offre.delete()
        self.assertEqual(Candidature.objects.count(), 0)

    def test_choix_de_statut(self):
        self.assertEqual(
            [valeur for valeur, _ in Candidature.STATUT_CHOICES],
            ["soumise", "en_cours", "acceptee", "refusee"],
        )


class PostulerTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        self.etudiant = creer_etudiant("etu")
        self.offre = creer_offre(self.entreprise)
        self.url = reverse("candidatures:postuler", args=[self.offre.pk])

    def test_visiteur_redirige_vers_la_connexion(self):
        self.assertRedirects(self.client.post(self.url), url_connexion_vers(self.url))
        self.assertEqual(Candidature.objects.count(), 0)

    def test_entreprise_et_admin_interdits(self):
        connexion(self.client, "acme")
        self.assertEqual(self.client.post(self.url).status_code, 403)
        self.client.logout()
        creer_admin("chef")
        connexion(self.client, "chef")
        self.assertEqual(self.client.post(self.url).status_code, 403)
        self.assertEqual(Candidature.objects.count(), 0)

    def test_get_refuse(self):
        connexion(self.client, "etu")
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_protection_csrf(self):
        client = Client(enforce_csrf_checks=True)
        connexion(client, "etu")
        self.assertEqual(client.post(self.url).status_code, 403)
        self.assertEqual(Candidature.objects.count(), 0)

    def test_candidature_valide(self):
        connexion(self.client, "etu")
        response = self.client.post(self.url, {"message": "  Je suis motivé  "})
        self.assertRedirects(response, reverse("candidatures:mes_candidatures"))
        candidature = Candidature.objects.get()
        self.assertEqual(candidature.etudiant, self.etudiant)
        self.assertEqual(candidature.offre, self.offre)
        self.assertEqual(candidature.statut, Candidature.STATUT_SOUMISE)
        self.assertEqual(candidature.message, "Je suis motivé")

    def test_candidature_sans_message(self):
        connexion(self.client, "etu")
        self.client.post(self.url)
        self.assertEqual(Candidature.objects.get().message, "")

    def test_pas_de_doublon(self):
        connexion(self.client, "etu")
        self.client.post(self.url)
        response = self.client.post(self.url, follow=True)
        self.assertEqual(Candidature.objects.count(), 1)
        self.assertContains(response, "déjà postulé")

    def test_offre_cloturee_refusee(self):
        self.offre.statut = Offre.STATUT_CLOTUREE
        self.offre.save()
        connexion(self.client, "etu")
        response = self.client.post(self.url)
        self.assertRedirects(response, reverse("offres:liste"))
        self.assertEqual(Candidature.objects.count(), 0)

    def test_offre_masquee_refusee(self):
        self.offre.statut = Offre.STATUT_MASQUEE
        self.offre.save()
        connexion(self.client, "etu")
        self.client.post(self.url)
        self.assertEqual(Candidature.objects.count(), 0)

    def test_offre_expiree_refusee(self):
        self.offre.date_limite = timezone.localdate() - timedelta(days=1)
        self.offre.save()
        connexion(self.client, "etu")
        self.client.post(self.url)
        self.assertEqual(Candidature.objects.count(), 0)

    def test_offre_le_dernier_jour_acceptee(self):
        self.offre.date_limite = timezone.localdate()
        self.offre.save()
        connexion(self.client, "etu")
        self.client.post(self.url)
        self.assertEqual(Candidature.objects.count(), 1)

    def test_offre_inexistante(self):
        connexion(self.client, "etu")
        response = self.client.post(reverse("candidatures:postuler", args=[9999]))
        self.assertEqual(response.status_code, 404)

    def test_l_etudiant_ne_peut_pas_choisir_son_statut(self):
        connexion(self.client, "etu")
        self.client.post(self.url, {"statut": "acceptee"})
        self.assertEqual(Candidature.objects.get().statut, Candidature.STATUT_SOUMISE)

    def test_profil_etudiant_cree_si_absent(self):
        from comptes.models import Etudiant, Utilisateur

        Utilisateur.objects.create_user(username="sansprofil", password=MDP, role="etudiant")
        connexion(self.client, "sansprofil")
        self.client.post(self.url)
        self.assertEqual(Etudiant.objects.filter(utilisateur__username="sansprofil").count(), 1)
        self.assertEqual(Candidature.objects.count(), 1)


class MesCandidaturesTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        self.etudiant = creer_etudiant("etu")
        self.autre_etudiant = creer_etudiant("etu2")
        self.url = reverse("candidatures:mes_candidatures")

    def test_visiteur_redirige(self):
        self.assertRedirects(self.client.get(self.url), url_connexion_vers(self.url))

    def test_entreprise_interdite(self):
        connexion(self.client, "acme")
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_aucune_candidature(self):
        connexion(self.client, "etu")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Vous n'avez pas encore postulé")

    def test_l_etudiant_ne_voit_que_ses_candidatures(self):
        offre1 = creer_offre(self.entreprise, titre="Offre 1")
        offre2 = creer_offre(self.entreprise, titre="Offre 2")
        Candidature.objects.create(etudiant=self.etudiant, offre=offre1)
        Candidature.objects.create(etudiant=self.autre_etudiant, offre=offre2)
        connexion(self.client, "etu")
        response = self.client.get(self.url)
        offres = [c.offre.titre for c in response.context["candidatures"]]
        self.assertEqual(offres, ["Offre 1"])
        self.assertContains(response, "Offre 1")
        self.assertNotContains(response, "Offre 2")

    def test_affiche_le_statut(self):
        offre = creer_offre(self.entreprise)
        Candidature.objects.create(
            etudiant=self.etudiant, offre=offre, statut=Candidature.STATUT_ACCEPTEE
        )
        connexion(self.client, "etu")
        self.assertContains(self.client.get(self.url), "Acceptée")


class CandidaturesOffreTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        self.autre_entreprise = creer_entreprise("autre")
        self.etudiant = creer_etudiant("etu", formation="Licence 3 Informatique")
        self.offre = creer_offre(self.entreprise)
        Candidature.objects.create(etudiant=self.etudiant, offre=self.offre)
        self.url = reverse("candidatures:candidatures_offre", args=[self.offre.pk])

    def test_visiteur_redirige(self):
        self.assertRedirects(self.client.get(self.url), url_connexion_vers(self.url))

    def test_etudiant_interdit(self):
        connexion(self.client, "etu")
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_proprietaire_voit_les_candidatures(self):
        connexion(self.client, "acme")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["candidatures"]), 1)
        self.assertContains(response, "etu")
        self.assertContains(response, "Licence 3 Informatique")

    def test_autre_entreprise_ne_voit_pas_les_candidatures(self):
        connexion(self.client, "autre")
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_offre_inexistante(self):
        connexion(self.client, "acme")
        url = reverse("candidatures:candidatures_offre", args=[9999])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_offre_sans_candidature(self):
        vide = creer_offre(self.entreprise, titre="Vide")
        connexion(self.client, "acme")
        response = self.client.get(reverse("candidatures:candidatures_offre", args=[vide.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aucune candidature")

    def test_une_offre_cloturee_reste_consultable_par_son_entreprise(self):
        self.offre.statut = Offre.STATUT_CLOTUREE
        self.offre.save()
        connexion(self.client, "acme")
        self.assertEqual(self.client.get(self.url).status_code, 200)


class ChangerStatutTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        self.autre_entreprise = creer_entreprise("autre")
        self.etudiant = creer_etudiant("etu")
        self.offre = creer_offre(self.entreprise)
        self.candidature = Candidature.objects.create(etudiant=self.etudiant, offre=self.offre)
        self.url = reverse("candidatures:changer_statut", args=[self.candidature.pk])
        self.retour = reverse("candidatures:candidatures_offre", args=[self.offre.pk])

    def statut(self):
        self.candidature.refresh_from_db()
        return self.candidature.statut

    def test_changement_valide_pour_chaque_statut(self):
        connexion(self.client, "acme")
        for valeur, _ in Candidature.STATUT_CHOICES:
            with self.subTest(statut=valeur):
                response = self.client.post(self.url, {"statut": valeur})
                self.assertRedirects(response, self.retour)
                self.assertEqual(self.statut(), valeur)

    def test_statut_invalide_ignore(self):
        connexion(self.client, "acme")
        response = self.client.post(self.url, {"statut": "n_importe_quoi"})
        self.assertRedirects(response, self.retour)
        self.assertEqual(self.statut(), Candidature.STATUT_SOUMISE)

    def test_statut_absent_ignore(self):
        connexion(self.client, "acme")
        self.client.post(self.url)
        self.assertEqual(self.statut(), Candidature.STATUT_SOUMISE)

    def test_get_refuse(self):
        connexion(self.client, "acme")
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_visiteur_redirige(self):
        response = self.client.post(self.url, {"statut": "acceptee"})
        self.assertRedirects(response, url_connexion_vers(self.url))
        self.assertEqual(self.statut(), Candidature.STATUT_SOUMISE)

    def test_etudiant_ne_peut_pas_changer_son_statut(self):
        connexion(self.client, "etu")
        self.assertEqual(self.client.post(self.url, {"statut": "acceptee"}).status_code, 403)
        self.assertEqual(self.statut(), Candidature.STATUT_SOUMISE)

    def test_autre_entreprise_ne_peut_pas_changer_le_statut(self):
        connexion(self.client, "autre")
        self.assertEqual(self.client.post(self.url, {"statut": "acceptee"}).status_code, 404)
        self.assertEqual(self.statut(), Candidature.STATUT_SOUMISE)

    def test_candidature_inexistante(self):
        connexion(self.client, "acme")
        url = reverse("candidatures:changer_statut", args=[9999])
        self.assertEqual(self.client.post(url, {"statut": "acceptee"}).status_code, 404)

    def test_protection_csrf(self):
        client = Client(enforce_csrf_checks=True)
        connexion(client, "acme")
        self.assertEqual(client.post(self.url, {"statut": "acceptee"}).status_code, 403)
        self.assertEqual(self.statut(), Candidature.STATUT_SOUMISE)


class ParcoursCompletTest(TestCase):
    """Scénario complet : publication, candidature, décision, tableaux de bord."""

    def test_parcours(self):
        creer_entreprise("acme")
        creer_etudiant("etu")

        entreprise = Client()
        connexion(entreprise, "acme")
        reponse = entreprise.post(
            reverse("offres:creer"),
            {
                "titre": "Stage Django",
                "description": "Projet web",
                "type_offre": "stage",
                "secteur": "informatique",
                "localisation": "Dakar",
                "date_limite": (timezone.localdate() + timedelta(days=30)).isoformat(),
            },
        )
        self.assertRedirects(reponse, reverse("offres:mes_offres"))
        offre = Offre.objects.get()

        etudiant = Client()
        connexion(etudiant, "etu")
        liste = etudiant.get(reverse("offres:liste"))
        self.assertEqual([o.pk for o in liste.context["page_obj"]], [offre.pk])
        etudiant.post(reverse("candidatures:postuler", args=[offre.pk]), {"message": "Bonjour"})
        candidature = Candidature.objects.get()
        self.assertEqual(candidature.statut, Candidature.STATUT_SOUMISE)

        entreprise.post(
            reverse("candidatures:changer_statut", args=[candidature.pk]),
            {"statut": "acceptee"},
        )
        candidature.refresh_from_db()
        self.assertEqual(candidature.statut, Candidature.STATUT_ACCEPTEE)

        mes = etudiant.get(reverse("candidatures:mes_candidatures"))
        self.assertContains(mes, "Acceptée")

        bord = entreprise.get(reverse("comptes:tableau_de_bord"))
        self.assertEqual(dict(bord.context["cartes"])["Candidatures reçues"], 1)
