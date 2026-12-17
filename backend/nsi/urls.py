from django.urls import path
from . import api

urlpatterns = [
    path('dictionaries/', api.Dictionaries.as_view()),
    path('medical-services/', api.MedicalServices.as_view()),
    path('medical-services/<int:pk>/', api.MedicalDetail.as_view()),
    path('dictionaries/<int:pk>/versions/', api.Versions.as_view()),
    path('import/', api.Import.as_view()),
    path('check-update/', api.CheckUpdate.as_view()),
    path('download/', api.Download.as_view()),
    path('versions/<int:pk>/comparison/', api.Comparison.as_view()),
    path('versions/<int:pk>/activate/', api.Activate.as_view()),
    path('versions/<int:pk>/matches/', api.Matches.as_view()),
    path('matches/<int:pk>/review/', api.MatchReview.as_view()),
]
