from pages.cms_access import cms_path
from django.urls import path
from . import api

urlpatterns = [
    cms_path('dictionaries/', api.Dictionaries),
    cms_path('medical-services/', api.MedicalServices),
    cms_path('medical-services/<int:pk>/', api.MedicalDetail),
    cms_path('dictionaries/<int:pk>/versions/', api.Versions),
    cms_path('import/', api.Import),
    cms_path('check-update/', api.CheckUpdate),
    cms_path('download/', api.Download),
    cms_path('versions/<int:pk>/comparison/', api.Comparison),
]
