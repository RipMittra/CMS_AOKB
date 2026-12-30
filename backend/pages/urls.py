from pages.cms_access import cms_path
from django.urls import path
from . import views
from .builder_api import BuilderPageList, BuilderPageDetail, DatabaseHealth
from .media_api import DocumentListCreate, MediaListCreate, VideoUpload
from .cms_api import PublicContactDirectory, CmsContactDirectory, CmsSetHome, CmsLinkOptions
from .cms_api import CmsPages, CmsPage, CmsPublish, CmsUnpublish, PublicResolve, PublicLegacyPages, CmsAllowedParents
from .medical_units_api import MedicalCenters, MedicalUnit, MedicalDepartmentDetail, MedicalCenterDepartments
from .medical_units_api import MedicalUnitPublish, MedicalDepartmentPublish
from .medical_units_api import MedicalPublishedUnit, MedicalPublishedDepartment
from .medical_units_api import MedicalDirectoryReadiness
from .services_api import Services, ServiceDetail, ServiceCategories, ServicePriceOptions
from .public_services_api import PublicServices
from .service_readiness import ServiceReadiness, ServiceLinkOptions
from .employee_directory import EmployeeDirectory, PublicEmployeeDirectory, PublicEmployeeReferences, EmployeeDraftReferences
from .employee_directory import EmployeeRecords, EmployeeDetail, EmployeePublish, EmployeeUnpublish, EmployeeDelete, EmployeeBulkPublish, PublicEmployee
from .prices_api import PriceRevisions, PriceConfirm, PriceRevisionDetail
from . import price_workspace_api as pw
from .service_publication import ServicePublish, ServiceUnpublish, ServicePublishBatch
from .service_excel_source import ServiceExcelPrices
from .news_api import CmsNewsDirectory, PublicNewsDirectory
from .reviews_api import CmsReviews, CmsReviewSettings, ModerateReview, PublicReviews, PublicReviewSettings
from .navigation_api import CmsNavigation, PublicNavigation

from .paid_services import PaidServiceWorkspace, PublicPaidServices
from .site_catalog import Directory, PublicServiceCatalog

from .paid_service_review import PaidServiceSource, PaidServicePdf, PaidServiceNsi, PaidServiceDecisions

urlpatterns = [
    path('api/public/reviews/', PublicReviews.as_view()),
    path('api/public/reviews/settings/', PublicReviewSettings.as_view()),
    cms_path('api/cms/reviews/', CmsReviews),
    cms_path('api/cms/reviews/settings/', CmsReviewSettings),
    cms_path('api/cms/reviews/<int:pk>/moderate/', ModerateReview),
    cms_path('api/cms/paid-services/rows/<str:pk>/source/', PaidServiceSource),
    cms_path('api/cms/paid-services/rows/<str:pk>/pdf/', PaidServicePdf),
    cms_path('api/cms/paid-services/nsi/', PaidServiceNsi),
    cms_path('api/cms/paid-services/decisions/', PaidServiceDecisions),
    cms_path('api/cms/paid-services/', PaidServiceWorkspace),
    cms_path('api/cms/service-catalog/', Directory),
    path('api/public/service-catalog/', PublicServiceCatalog.as_view()),
    path('api/public/paid-services/', PublicPaidServices.as_view()),
    cms_path('api/cms/price-workspace/revisions/',pw.Revisions),
    cms_path('api/cms/price-workspace/revisions/<uuid:pk>/',pw.Revision),
    cms_path('api/cms/price-workspace/revisions/<uuid:pk>/items/',pw.Items),
    cms_path('api/cms/price-workspace/revisions/<uuid:pk>/confirm/',pw.Confirm),
    cms_path('api/cms/price-workspace/items/<uuid:pk>/',pw.Item),
    cms_path('api/cms/price-workspace/imports/',pw.Imports),
    cms_path('api/cms/price-workspace/imports/<uuid:pk>/rows/',pw.ImportRows),
    cms_path('api/cms/price-workspace/imports/<uuid:pk>/source/',pw.ImportSource),
    cms_path('api/cms/price-workspace/imports/<uuid:pk>/pages/<int:number>/',pw.ImportPage),
    cms_path('api/cms/price-workspace/imports/<uuid:pk>/pages/<int:number>/verify/',pw.VerifyPage),
    cms_path('api/cms/price-workspace/imports/<uuid:pk>/rows/add/',pw.AddImportRow),
    cms_path('api/cms/price-workspace/imports/<uuid:pk>/retry/',pw.RetryImport),
    cms_path('api/cms/price-workspace/imports/<uuid:pk>/verify-batch/',pw.VerifyBatch),
    cms_path('api/cms/price-workspace/import-rows/<uuid:pk>/review/',pw.ReviewRow),
    cms_path('api/cms/price-workspace/import-rows/<uuid:pk>/preview/',pw.ImportRowPreview),
    cms_path('api/cms/price-workspace/imports/<uuid:pk>/commit/',pw.CommitImport),

    path('api/public/contact-directory/', PublicContactDirectory.as_view()),
    cms_path('api/cms/employees/resolve/', EmployeeDraftReferences, name='cms-employee-drafts'),
    cms_path('api/cms/employees/', EmployeeRecords, name='cms-employees'),
    cms_path('api/cms/employees/bulk-publish/', EmployeeBulkPublish, name='cms-employees-bulk-publish'),
    cms_path('api/cms/employees/<int:pk>/', EmployeeDetail, name='cms-employee'),
    cms_path('api/cms/employees/<int:pk>/publish/', EmployeePublish, name='cms-employee-publish'),
    cms_path('api/cms/employees/<int:pk>/unpublish/', EmployeeUnpublish, name='cms-employee-unpublish'),
    cms_path('api/cms/employees/<int:pk>/delete/', EmployeeDelete, name='cms-employee-delete'),
    path('api/public/employees/by-slug/', PublicEmployee.as_view(), name='public-employee-slug'),
    path('api/public/employees/<int:pk>/', PublicEmployee.as_view(), name='public-employee'),
    path('api/public/employees/', PublicEmployeeDirectory.as_view(), name='public-employees'),
    path('api/public/employees/resolve/', PublicEmployeeReferences.as_view(), name='public-employee-references'),
    cms_path('api/cms/navigation/', CmsNavigation, name='cms-navigation'),
    path('api/public/navigation/', PublicNavigation.as_view(), name='public-navigation'),
    cms_path('api/cms/contact-directory/', CmsContactDirectory, name='cms-contact-directory'),
    cms_path('api/cms/news/', CmsNewsDirectory, name='cms-news'),
    path('api/public/news/', PublicNewsDirectory.as_view(), name='public-news'),
    cms_path('api/cms/services/publish-batch/',ServicePublishBatch,name='cms-service-publish-batch'),
    cms_path('api/cms/services/excel-prices/',ServiceExcelPrices,name='cms-service-excel-prices'),
    cms_path('api/cms/services/<uuid:pk>/publish/',ServicePublish,name='cms-service-publish'),
    cms_path('api/cms/services/<uuid:pk>/unpublish/',ServiceUnpublish,name='cms-service-unpublish'),
    cms_path('api/cms/price-revisions/',PriceRevisions,name='cms-price-revisions'),
    cms_path('api/cms/price-revisions/<uuid:pk>/',PriceRevisionDetail,name='cms-price-revision-detail'),
    cms_path('api/cms/price-revisions/<uuid:pk>/confirm/',PriceConfirm,name='cms-price-confirm'),
    cms_path('api/cms/services/<uuid:pk>/readiness/',ServiceReadiness,name='cms-service-readiness'),
    cms_path('api/cms/service-link-options/',ServiceLinkOptions,name='cms-service-link-options'),
    cms_path('api/cms/employee-directory/', EmployeeDirectory, name='cms-employee-directory'),
    path('api/public/services/', PublicServices.as_view(), name='public-services'),
    cms_path('api/cms/service-price-options/', ServicePriceOptions),
    cms_path('api/cms/services/', Services, name='cms-services'),
    cms_path('api/cms/services/<uuid:pk>/', ServiceDetail, name='cms-service-detail'),
    cms_path('api/cms/service-categories/', ServiceCategories, name='cms-service-categories'),
    cms_path('api/cms/medical-directory/readiness/',MedicalDirectoryReadiness,name='cms-medical-directory-readiness'),
    cms_path('api/cms/medical-centers/<uuid:pk>/published/',MedicalPublishedUnit,name='cms-medical-center-published'),
    cms_path('api/cms/medical-departments/<uuid:pk>/published/',MedicalPublishedDepartment,name='cms-medical-department-published'),
    cms_path('api/cms/medical-centers/<uuid:pk>/publish/',MedicalUnitPublish,name='cms-medical-center-publish'),
    cms_path('api/cms/medical-departments/<uuid:pk>/publish/',MedicalDepartmentPublish,name='cms-medical-department-publish'),
    cms_path('api/cms/medical-centers/',MedicalCenters,name='cms-medical-centers'),
    cms_path('api/cms/medical-centers/<uuid:pk>/departments/',MedicalCenterDepartments,name='cms-center-departments'),
    cms_path('api/cms/medical-centers/<uuid:pk>/',MedicalUnit,name='cms-medical-center'),
    cms_path('api/cms/medical-departments/<uuid:pk>/',MedicalDepartmentDetail,name='cms-medical-department'),
    cms_path('api/cms/link-options/', CmsLinkOptions, name='cms-link-options'),
    cms_path('api/cms/pages/<int:pk>/set-home/',CmsSetHome,name='cms-set-home'),
    cms_path('api/cms/pages/', CmsPages, name='cms-pages'),
    cms_path('api/cms/allowed-parents/', CmsAllowedParents, name='cms-allowed-parents'),
    cms_path('api/cms/pages/<int:pk>/', CmsPage, name='cms-page'),
    cms_path('api/cms/pages/<int:pk>/publish/', CmsPublish, name='cms-publish'),
    cms_path('api/cms/pages/<int:pk>/unpublish/', CmsUnpublish, name='cms-unpublish'),
    path('api/public/pages/resolve/', PublicResolve.as_view(), name='public-page-resolve'),
    cms_path('api/media/', MediaListCreate, name='builder-media'),
    cms_path('api/documents/', DocumentListCreate, name='builder-documents'),
    cms_path('api/videos/', VideoUpload, name='builder-video-upload'),
    cms_path('api/pages/', BuilderPageList, name='builder-pages'),
    cms_path('api/pages/<int:pk>/', BuilderPageDetail, name='builder-page'),
    path('api/database-health/', DatabaseHealth.as_view(), name='database-health'),
    # Главная страница Django
    path('', views.home, name='home'),

    # Проверка доступности API
    path('api/health/', views.api_health, name='api_health'),

    # Авторизация
    path('api/auth/csrf/', views.csrf_token, name='auth-csrf'),
    path('api/auth/login/', views.auth_login, name='auth-login'),
    path('api/auth/logout/', views.auth_logout, name='auth-logout'),
    path('api/auth/me/', views.auth_me, name='auth-me'),

    # Публичный API
    path(
        'api/public/pages/',
        PublicLegacyPages.as_view(),
        name='public-page-list'
    ),
    path(
        'api/public/pages/<slug:slug>/',
        PublicLegacyPages.as_view(),
        name='public-page-detail'
    ),

    # Административный API
    cms_path(
        'api/admin/pages/',
        views.AdminPageListCreateAPIView,
        name='admin-page-list'
    ),
    cms_path(
        'api/admin/pages/<int:pk>/',
        views.AdminPageDetailAPIView,
        name='admin-page-detail'
    ),
    cms_path(
        'api/admin/pages/<int:pk>/publish/',
        views.PagePublishAPIView,
        name='page-publish'
    ),
]
