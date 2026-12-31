from django.urls import path

from . import views

app_name = "offres"

urlpatterns = [
    path("", views.liste, name="liste"),
    path("nouvelle/", views.creer, name="creer"),
    path("mes-offres/", views.mes_offres, name="mes_offres"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/modifier/", views.modifier, name="modifier"),
    path("<int:pk>/cloturer/", views.cloturer, name="cloturer"),
]
