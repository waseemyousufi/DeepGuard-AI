from django.urls import path, re_path

from backend.api import views


urlpatterns = [
    path("api/models/", views.Models.as_view(), name="models"),
    path("api/analysis/", views.Analysis.as_view(), name="analysis"),
    path("api/decisions/", views.Decisions.as_view(), name="decisions"),
    path("api/evaluation/", views.Evaluation.as_view(), name="evaluation"),
    re_path(r"^api/downloads/(?P<filename>[^/]+)/?$", views.Download.as_view(), name="download"),
]
