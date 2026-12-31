from django.urls import path

from . import views

app_name = "candidatures"

urlpatterns = [
    path("mes-candidatures/", views.mes_candidatures, name="mes_candidatures"),
    path("postuler/<int:offre_id>/", views.postuler, name="postuler"),
    path("offre/<int:offre_id>/", views.candidatures_offre, name="candidatures_offre"),
    path("<int:pk>/statut/", views.changer_statut, name="changer_statut"),
]
