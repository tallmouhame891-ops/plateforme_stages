"""Tests de l'application offres."""
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from candidatures.models import Candidature
from comptes.outils_tests import (
    MDP,
    creer_admin,
    creer_entreprise,
    creer_etudiant,
    creer_offre,
)

from .forms import OffreForm
from .models import Offre


def dans(jours):
    """Date d'aujourd'hui décalée de *jours* jours (négatif = passé)."""
    return timezone.localdate() + timedelta(days=jours)


def connexion(client, nom):
    assert client.login(username=nom, password=MDP)


def url_connexion_vers(url):
    return f"{reverse('comptes:connexion')}?next={url}"


class OffreModeleTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")

    def test_str(self):
        offre = creer_offre(self.entreprise, titre="Stage web")
        self.assertEqual(str(offre), "Stage web (acme)")

    def test_valeurs_par_defaut(self):
        offre = creer_offre(self.entreprise)
        self.assertEqual(offre.statut, Offre.STATUT_OUVERTE)
        self.assertIsNotNone(offre.date_publication)

    def test_est_ouverte_selon_statut_et_date(self):
        self.assertTrue(creer_offre(self.entreprise).est_ouverte())
        self.assertTrue(creer_offre(self.entreprise, date_limite=dans(0)).est_ouverte())
        self.assertFalse(creer_offre(self.entreprise, date_limite=dans(-1)).est_ouverte())
        self.assertFalse(
            creer_offre(self.entreprise, statut=Offre.STATUT_CLOTUREE).est_ouverte()
        )
        self.assertFalse(
            creer_offre(self.entreprise, statut=Offre.STATUT_MASQUEE).est_ouverte()
        )

    def test_ouvertes_exclut_fermees_masquees_et_expirees(self):
        ouverte = creer_offre(self.entreprise, titre="ouverte")
        creer_offre(self.entreprise, titre="cloturee", statut=Offre.STATUT_CLOTUREE)
        creer_offre(self.entreprise, titre="masquee", statut=Offre.STATUT_MASQUEE)
        creer_offre(self.entreprise, titre="expiree", date_limite=dans(-3))
        self.assertEqual(list(Offre.objects.ouvertes()), [ouverte])

    def test_suppression_entreprise_supprime_ses_offres(self):
        creer_offre(self.entreprise)
        self.entreprise.utilisateur.delete()
        self.assertEqual(Offre.objects.count(), 0)


class OffreFormTests(TestCase):
    def donnees(self, **extra):
        donnees = {
            "titre": "Stage",
            "description": "Description",
            "type_offre": "stage",
            "secteur": "informatique",
            "localisation": "Dakar",
            "date_limite": dans(5).isoformat(),
        }
        donnees.update(extra)
        return donnees

    def test_formulaire_valide(self):
        self.assertTrue(OffreForm(data=self.donnees()).is_valid())

    def test_date_aujourdhui_acceptee(self):
        self.assertTrue(OffreForm(data=self.donnees(date_limite=dans(0).isoformat())).is_valid())

    def test_date_passee_refusee(self):
        form = OffreForm(data=self.donnees(date_limite=dans(-1).isoformat()))
        self.assertFalse(form.is_valid())
        self.assertIn("date_limite", form.errors)

    def test_titre_obligatoire(self):
        form = OffreForm(data=self.donnees(titre=""))
        self.assertFalse(form.is_valid())
        self.assertIn("titre", form.errors)

    def test_type_inconnu_refuse(self):
        form = OffreForm(data=self.donnees(type_offre="benevolat"))
        self.assertFalse(form.is_valid())
        self.assertIn("type_offre", form.errors)

    def test_le_statut_et_l_entreprise_ne_sont_pas_modifiables_par_le_formulaire(self):
        self.assertNotIn("statut", OffreForm().fields)
        self.assertNotIn("entreprise", OffreForm().fields)


class ListeOffresTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        self.url = reverse("offres:liste")

    def titres(self, response):
        return [offre.titre for offre in response.context["page_obj"]]

    def test_liste_publique_sans_connexion(self):
        creer_offre(self.entreprise, titre="Offre visible")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.titres(response), ["Offre visible"])

    def test_n_affiche_que_les_offres_ouvertes(self):
        creer_offre(self.entreprise, titre="Ouverte")
        creer_offre(self.entreprise, titre="Cloturee", statut=Offre.STATUT_CLOTUREE)
        creer_offre(self.entreprise, titre="Masquee", statut=Offre.STATUT_MASQUEE)
        creer_offre(self.entreprise, titre="Expiree", date_limite=dans(-1))
        self.assertEqual(self.titres(self.client.get(self.url)), ["Ouverte"])

    def test_page_vide(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.titres(response), [])
        self.assertContains(response, "Aucune offre")

    def test_recherche_par_mot_cle_dans_titre_ou_description(self):
        creer_offre(self.entreprise, titre="Comptable", description="Tenue des livres")
        creer_offre(self.entreprise, titre="Developpeur", description="Poste de comptable aide")
        creer_offre(self.entreprise, titre="Infirmier", description="Soins")
        response = self.client.get(self.url, {"q": "comptable"})
        self.assertCountEqual(self.titres(response), ["Comptable", "Developpeur"])

    def test_filtre_par_type(self):
        creer_offre(self.entreprise, titre="S", type_offre=Offre.TYPE_STAGE)
        creer_offre(self.entreprise, titre="E", type_offre=Offre.TYPE_EMPLOI)
        self.assertEqual(self.titres(self.client.get(self.url, {"type_offre": "emploi"})), ["E"])
        self.assertEqual(self.titres(self.client.get(self.url, {"type_offre": "stage"})), ["S"])

    def test_filtre_par_secteur(self):
        creer_offre(self.entreprise, titre="Info", secteur="informatique")
        creer_offre(self.entreprise, titre="Sante", secteur="sante")
        self.assertEqual(self.titres(self.client.get(self.url, {"secteur": "sante"})), ["Sante"])

    def test_filtre_par_localisation_partielle_et_sans_casse(self):
        creer_offre(self.entreprise, titre="A", localisation="Dakar Plateau")
        creer_offre(self.entreprise, titre="B", localisation="Thies")
        self.assertEqual(self.titres(self.client.get(self.url, {"localisation": "dakar"})), ["A"])

    def test_filtre_par_date_limite(self):
        creer_offre(self.entreprise, titre="Proche", date_limite=dans(5))
        creer_offre(self.entreprise, titre="Lointaine", date_limite=dans(40))
        response = self.client.get(self.url, {"date_limite_avant": dans(10).isoformat()})
        self.assertEqual(self.titres(response), ["Proche"])
        # La date limite choisie est incluse.
        response = self.client.get(self.url, {"date_limite_avant": dans(5).isoformat()})
        self.assertEqual(self.titres(response), ["Proche"])

    def test_filtres_combines(self):
        creer_offre(self.entreprise, titre="Bon", type_offre="stage", secteur="sante", localisation="Dakar")
        creer_offre(self.entreprise, titre="Mauvais type", type_offre="emploi", secteur="sante", localisation="Dakar")
        creer_offre(self.entreprise, titre="Mauvais lieu", type_offre="stage", secteur="sante", localisation="Thies")
        response = self.client.get(
            self.url, {"type_offre": "stage", "secteur": "sante", "localisation": "Dakar"}
        )
        self.assertEqual(self.titres(response), ["Bon"])

    def test_date_invalide_ignoree_sans_erreur(self):
        creer_offre(self.entreprise, titre="A")
        response = self.client.get(self.url, {"date_limite_avant": "pas-une-date"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.titres(response), ["A"])

    def test_pagination(self):
        for i in range(7):
            creer_offre(self.entreprise, titre=f"Offre {i}")
        page1 = self.client.get(self.url)
        self.assertEqual(len(page1.context["page_obj"]), 6)
        self.assertTrue(page1.context["page_obj"].has_next())
        page2 = self.client.get(self.url, {"page": 2})
        self.assertEqual(len(page2.context["page_obj"]), 1)
        self.assertFalse(page2.context["page_obj"].has_next())

    def test_numero_de_page_invalide_ne_plante_pas(self):
        creer_offre(self.entreprise)
        self.assertEqual(self.client.get(self.url, {"page": "abc"}).status_code, 200)
        self.assertEqual(self.client.get(self.url, {"page": 999}).status_code, 200)

    def test_pagination_conserve_les_filtres(self):
        for i in range(7):
            creer_offre(self.entreprise, titre=f"Offre {i}", secteur="sante")
        response = self.client.get(self.url, {"secteur": "sante"})
        self.assertContains(response, "secteur=sante&amp;page=2")


class DetailOffreTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        self.autre_entreprise = creer_entreprise("autre")
        self.etudiant = creer_etudiant("etu")
        self.offre = creer_offre(self.entreprise, titre="Offre ouverte")
        self.url = reverse("offres:detail", args=[self.offre.pk])

    def test_visiteur_voit_une_offre_ouverte(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Offre ouverte")
        self.assertFalse(response.context["peut_postuler"])

    def test_offre_inexistante(self):
        self.assertEqual(self.client.get(reverse("offres:detail", args=[9999])).status_code, 404)

    def test_offres_non_ouvertes_cachees_au_public(self):
        for kwargs in (
            {"statut": Offre.STATUT_CLOTUREE},
            {"statut": Offre.STATUT_MASQUEE},
            {"date_limite": dans(-2)},
        ):
            with self.subTest(**{k: str(v) for k, v in kwargs.items()}):
                offre = creer_offre(self.entreprise, **kwargs)
                url = reverse("offres:detail", args=[offre.pk])
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_offre_fermee_visible_par_son_proprietaire_et_l_admin(self):
        offre = creer_offre(self.entreprise, statut=Offre.STATUT_CLOTUREE)
        url = reverse("offres:detail", args=[offre.pk])
        connexion(self.client, "acme")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.logout()
        creer_admin("chef")
        connexion(self.client, "chef")
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_offre_fermee_cachee_a_une_autre_entreprise_et_a_un_etudiant(self):
        offre = creer_offre(self.entreprise, statut=Offre.STATUT_CLOTUREE)
        url = reverse("offres:detail", args=[offre.pk])
        connexion(self.client, "autre")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.logout()
        connexion(self.client, "etu")
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_etudiant_ayant_postule_voit_l_offre_meme_fermee(self):
        offre = creer_offre(self.entreprise, statut=Offre.STATUT_CLOTUREE)
        Candidature.objects.create(etudiant=self.etudiant, offre=offre)
        connexion(self.client, "etu")
        response = self.client.get(reverse("offres:detail", args=[offre.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["deja_postule"])
        self.assertFalse(response.context["peut_postuler"])

    def test_etudiant_peut_postuler_puis_plus_apres_candidature(self):
        connexion(self.client, "etu")
        response = self.client.get(self.url)
        self.assertTrue(response.context["peut_postuler"])
        self.assertContains(response, "Envoyer ma candidature")
        Candidature.objects.create(etudiant=self.etudiant, offre=self.offre)
        response = self.client.get(self.url)
        self.assertFalse(response.context["peut_postuler"])
        self.assertContains(response, "déjà postulé")
        self.assertNotContains(response, "Envoyer ma candidature")

    def test_entreprise_proprietaire_voit_les_actions(self):
        connexion(self.client, "acme")
        response = self.client.get(self.url)
        self.assertTrue(response.context["est_proprietaire"])
        self.assertFalse(response.context["peut_postuler"])
        self.assertContains(response, reverse("offres:modifier", args=[self.offre.pk]))

    def test_autre_entreprise_n_est_pas_proprietaire(self):
        connexion(self.client, "autre")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["est_proprietaire"])
        self.assertNotContains(response, reverse("offres:modifier", args=[self.offre.pk]))


class CreerOffreTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        creer_etudiant("etu")
        self.url = reverse("offres:creer")

    def donnees(self, **extra):
        donnees = {
            "titre": "Nouveau stage",
            "description": "Une description",
            "type_offre": "stage",
            "secteur": "informatique",
            "localisation": "Dakar",
            "date_limite": dans(15).isoformat(),
        }
        donnees.update(extra)
        return donnees

    def test_visiteur_redirige_vers_la_connexion(self):
        self.assertRedirects(self.client.get(self.url), url_connexion_vers(self.url))
        self.assertRedirects(
            self.client.post(self.url, self.donnees()), url_connexion_vers(self.url)
        )
        self.assertEqual(Offre.objects.count(), 0)

    def test_etudiant_interdit(self):
        connexion(self.client, "etu")
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, self.donnees()).status_code, 403)
        self.assertEqual(Offre.objects.count(), 0)

    def test_administrateur_interdit(self):
        creer_admin("chef")
        connexion(self.client, "chef")
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_entreprise_voit_le_formulaire(self):
        connexion(self.client, "acme")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Publier une offre")

    def test_creation_valide(self):
        connexion(self.client, "acme")
        response = self.client.post(self.url, self.donnees())
        self.assertRedirects(response, reverse("offres:mes_offres"))
        offre = Offre.objects.get()
        self.assertEqual(offre.titre, "Nouveau stage")
        self.assertEqual(offre.entreprise, self.entreprise)
        self.assertEqual(offre.statut, Offre.STATUT_OUVERTE)

    def test_l_entreprise_ne_peut_pas_forcer_le_statut_ni_l_entreprise(self):
        autre = creer_entreprise("autre")
        connexion(self.client, "acme")
        self.client.post(
            self.url,
            self.donnees(statut="masquee", entreprise=autre.pk),
        )
        offre = Offre.objects.get()
        self.assertEqual(offre.entreprise, self.entreprise)
        self.assertEqual(offre.statut, Offre.STATUT_OUVERTE)

    def test_date_passee_refusee(self):
        connexion(self.client, "acme")
        response = self.client.post(self.url, self.donnees(date_limite=dans(-1).isoformat()))
        self.assertEqual(response.status_code, 200)
        self.assertIn("date_limite", response.context["form"].errors)
        self.assertEqual(Offre.objects.count(), 0)

    def test_champs_obligatoires(self):
        connexion(self.client, "acme")
        for champ in ("titre", "description", "localisation", "date_limite"):
            with self.subTest(champ=champ):
                response = self.client.post(self.url, self.donnees(**{champ: ""}))
                self.assertEqual(response.status_code, 200)
                self.assertIn(champ, response.context["form"].errors)
        self.assertEqual(Offre.objects.count(), 0)


class ModifierOffreTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        creer_entreprise("autre")
        creer_etudiant("etu")
        self.offre = creer_offre(self.entreprise, titre="Ancien titre")
        self.url = reverse("offres:modifier", args=[self.offre.pk])

    def donnees(self, **extra):
        donnees = {
            "titre": "Nouveau titre",
            "description": "Nouvelle description",
            "type_offre": "emploi",
            "secteur": "finance",
            "localisation": "Thies",
            "date_limite": dans(20).isoformat(),
        }
        donnees.update(extra)
        return donnees

    def test_visiteur_redirige(self):
        self.assertRedirects(self.client.get(self.url), url_connexion_vers(self.url))

    def test_etudiant_interdit(self):
        connexion(self.client, "etu")
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_formulaire_prerempli_avec_date_iso(self):
        connexion(self.client, "acme")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ancien titre")
        self.assertContains(response, f'value="{self.offre.date_limite.isoformat()}"')

    def test_modification_par_le_proprietaire(self):
        connexion(self.client, "acme")
        response = self.client.post(self.url, self.donnees())
        self.assertRedirects(response, reverse("offres:mes_offres"))
        self.offre.refresh_from_db()
        self.assertEqual(self.offre.titre, "Nouveau titre")
        self.assertEqual(self.offre.type_offre, "emploi")
        self.assertEqual(self.offre.localisation, "Thies")

    def test_une_autre_entreprise_ne_peut_pas_modifier(self):
        connexion(self.client, "autre")
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, self.donnees()).status_code, 404)
        self.offre.refresh_from_db()
        self.assertEqual(self.offre.titre, "Ancien titre")

    def test_offre_inexistante(self):
        connexion(self.client, "acme")
        self.assertEqual(
            self.client.get(reverse("offres:modifier", args=[9999])).status_code, 404
        )

    def test_date_inchangee_acceptee_meme_si_depassee(self):
        offre = creer_offre(self.entreprise, titre="Vieille offre", date_limite=dans(-5))
        connexion(self.client, "acme")
        response = self.client.post(
            reverse("offres:modifier", args=[offre.pk]),
            self.donnees(date_limite=offre.date_limite.isoformat()),
        )
        self.assertRedirects(response, reverse("offres:mes_offres"))
        offre.refresh_from_db()
        self.assertEqual(offre.titre, "Nouveau titre")

    def test_nouvelle_date_passee_refusee(self):
        connexion(self.client, "acme")
        response = self.client.post(self.url, self.donnees(date_limite=dans(-1).isoformat()))
        self.assertEqual(response.status_code, 200)
        self.assertIn("date_limite", response.context["form"].errors)
        self.offre.refresh_from_db()
        self.assertEqual(self.offre.titre, "Ancien titre")


class CloturerOffreTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        creer_entreprise("autre")
        creer_etudiant("etu")
        self.offre = creer_offre(self.entreprise)
        self.url = reverse("offres:cloturer", args=[self.offre.pk])

    def statut(self):
        self.offre.refresh_from_db()
        return self.offre.statut

    def test_cloture_par_le_proprietaire(self):
        connexion(self.client, "acme")
        response = self.client.post(self.url)
        self.assertRedirects(response, reverse("offres:mes_offres"))
        self.assertEqual(self.statut(), Offre.STATUT_CLOTUREE)

    def test_une_offre_cloturee_disparait_de_la_liste_publique(self):
        connexion(self.client, "acme")
        self.client.post(self.url)
        response = self.client.get(reverse("offres:liste"))
        self.assertEqual(len(response.context["page_obj"]), 0)

    def test_get_refuse(self):
        connexion(self.client, "acme")
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.assertEqual(self.statut(), Offre.STATUT_OUVERTE)

    def test_visiteur_redirige(self):
        self.assertRedirects(self.client.post(self.url), url_connexion_vers(self.url))
        self.assertEqual(self.statut(), Offre.STATUT_OUVERTE)

    def test_etudiant_interdit(self):
        connexion(self.client, "etu")
        self.assertEqual(self.client.post(self.url).status_code, 403)
        self.assertEqual(self.statut(), Offre.STATUT_OUVERTE)

    def test_autre_entreprise_ne_peut_pas_cloturer(self):
        connexion(self.client, "autre")
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertEqual(self.statut(), Offre.STATUT_OUVERTE)


class MesOffresTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        self.autre = creer_entreprise("autre")
        self.url = reverse("offres:mes_offres")

    def test_visiteur_redirige(self):
        self.assertRedirects(self.client.get(self.url), url_connexion_vers(self.url))

    def test_etudiant_interdit(self):
        creer_etudiant("etu")
        connexion(self.client, "etu")
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_n_affiche_que_les_offres_de_l_entreprise(self):
        creer_offre(self.entreprise, titre="Mienne")
        creer_offre(self.entreprise, titre="Cloturee", statut=Offre.STATUT_CLOTUREE)
        creer_offre(self.autre, titre="Pas la mienne")
        connexion(self.client, "acme")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        titres = sorted(o.titre for o in response.context["offres"])
        self.assertEqual(titres, ["Cloturee", "Mienne"])

    def test_compte_les_candidatures_par_offre(self):
        offre = creer_offre(self.entreprise, titre="Populaire")
        creer_offre(self.entreprise, titre="Solitaire")
        for i in range(3):
            Candidature.objects.create(etudiant=creer_etudiant(f"e{i}"), offre=offre)
        connexion(self.client, "acme")
        offres = {o.titre: o.nb_candidatures for o in self.client.get(self.url).context["offres"]}
        self.assertEqual(offres, {"Populaire": 3, "Solitaire": 0})

    def test_aucune_offre(self):
        connexion(self.client, "acme")
        self.assertContains(self.client.get(self.url), "Vous n'avez pas encore publié")


class AdministrationOffresTests(TestCase):
    def setUp(self):
        self.entreprise = creer_entreprise("acme")
        self.offre = creer_offre(self.entreprise)
        creer_admin("chef")
        connexion(self.client, "chef")
        self.url = reverse("admin:offres_offre_changelist")

    def lancer(self, action):
        return self.client.post(
            self.url, {"action": action, "_selected_action": [self.offre.pk]}
        )

    def test_liste_admin_accessible(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_masquer_puis_publier(self):
        self.lancer("masquer_offres")
        self.offre.refresh_from_db()
        self.assertEqual(self.offre.statut, Offre.STATUT_MASQUEE)
        self.assertFalse(Offre.objects.ouvertes().exists())
        self.lancer("publier_offres")
        self.offre.refresh_from_db()
        self.assertEqual(self.offre.statut, Offre.STATUT_OUVERTE)
        self.assertTrue(Offre.objects.ouvertes().exists())
