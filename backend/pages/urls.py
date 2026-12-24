from django.urls import path
from . import views
from .builder_api import BuilderPageList, BuilderPageDetail, DatabaseHealth
from .media_api import DocumentListCreate, MediaListCreate
from .cms_api import PublicContactDirectory, CmsContactDirectory, CmsSetHome, CmsLinkOptions
from .cms_api import CmsPages, CmsPage, CmsPublish, CmsUnpublish, PublicResolve, PublicLegacyPages, CmsAllowedParents
from .medical_units_api import MedicalCenters, MedicalUnit, MedicalDepartmentDetail, MedicalCenterDepartments
from .medical_units_api import MedicalUnitPublish, MedicalDepartmentPublish
from .medical_units_api import MedicalPublishedUnit, MedicalPublishedDepartment
from .medical_units_api import MedicalDirectoryReadiness
from .services_api import Services, ServiceDetail, ServiceCategories, ServicePriceOptions
from .public_services_api import PublicServices
from .service_readiness import ServiceReadiness, ServiceLinkOptions
from .employee_directory import EmployeeDirectory, PublicEmployeeDirectory, PublicEmployeeReferences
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
    path('api/cms/reviews/', CmsReviews.as_view()),
    path('api/cms/reviews/settings/', CmsReviewSettings.as_view()),
    path('api/cms/reviews/<int:pk>/moderate/', ModerateReview.as_view()),
    path('api/cms/paid-services/rows/<str:pk>/source/', PaidServiceSource.as_view()),
    path('api/cms/paid-services/rows/<str:pk>/pdf/', PaidServicePdf.as_view()),
    path('api/cms/paid-services/nsi/', PaidServiceNsi.as_view()),
    path('api/cms/paid-services/decisions/', PaidServiceDecisions.as_view()),
    path('api/cms/paid-services/', PaidServiceWorkspace.as_view()),
    path('api/cms/service-catalog/', Directory.as_view()),
    path('api/public/service-catalog/', PublicServiceCatalog.as_view()),
    path('api/public/paid-services/', PublicPaidServices.as_view()),
    path('api/cms/price-workspace/revisions/',pw.Revisions.as_view()),
    path('api/cms/price-workspace/revisions/<uuid:pk>/',pw.Revision.as_view()),
    path('api/cms/price-workspace/revisions/<uuid:pk>/items/',pw.Items.as_view()),
    path('api/cms/price-workspace/revisions/<uuid:pk>/confirm/',pw.Confirm.as_view()),
    path('api/cms/price-workspace/items/<uuid:pk>/',pw.Item.as_view()),
    path('api/cms/price-workspace/imports/',pw.Imports.as_view()),
    path('api/cms/price-workspace/imports/<uuid:pk>/rows/',pw.ImportRows.as_view()),
    path('api/cms/price-workspace/imports/<uuid:pk>/source/',pw.ImportSource.as_view()),
    path('api/cms/price-workspace/imports/<uuid:pk>/pages/<int:number>/',pw.ImportPage.as_view()),
    path('api/cms/price-workspace/imports/<uuid:pk>/pages/<int:number>/verify/',pw.VerifyPage.as_view()),
    path('api/cms/price-workspace/imports/<uuid:pk>/rows/add/',pw.AddImportRow.as_view()),
    path('api/cms/price-workspace/imports/<uuid:pk>/retry/',pw.RetryImport.as_view()),
    path('api/cms/price-workspace/imports/<uuid:pk>/verify-batch/',pw.VerifyBatch.as_view()),
    path('api/cms/price-workspace/import-rows/<uuid:pk>/review/',pw.ReviewRow.as_view()),
    path('api/cms/price-workspace/import-rows/<uuid:pk>/preview/',pw.ImportRowPreview.as_view()),
    path('api/cms/price-workspace/imports/<uuid:pk>/commit/',pw.CommitImport.as_view()),

    path('api/public/contact-directory/', PublicContactDirectory.as_view()),
    path('api/cms/employees/', EmployeeRecords.as_view(), name='cms-employees'),
    path('api/cms/employees/bulk-publish/', EmployeeBulkPublish.as_view(), name='cms-employees-bulk-publish'),
    path('api/cms/employees/<int:pk>/', EmployeeDetail.as_view(), name='cms-employee'),
    path('api/cms/employees/<int:pk>/publish/', EmployeePublish.as_view(), name='cms-employee-publish'),
    path('api/cms/employees/<int:pk>/unpublish/', EmployeeUnpublish.as_view(), name='cms-employee-unpublish'),
    path('api/cms/employees/<int:pk>/delete/', EmployeeDelete.as_view(), name='cms-employee-delete'),
    path('api/public/employees/by-slug/', PublicEmployee.as_view(), name='public-employee-slug'),
    path('api/public/employees/<int:pk>/', PublicEmployee.as_view(), name='public-employee'),
    path('api/public/employees/', PublicEmployeeDirectory.as_view(), name='public-employees'),
    path('api/public/employees/resolve/', PublicEmployeeReferences.as_view(), name='public-employee-references'),
    path('api/cms/navigation/', CmsNavigation.as_view(), name='cms-navigation'),
    path('api/public/navigation/', PublicNavigation.as_view(), name='public-navigation'),
    path('api/cms/contact-directory/', CmsContactDirectory.as_view(), name='cms-contact-directory'),
    path('api/cms/news/', CmsNewsDirectory.as_view(), name='cms-news'),
    path('api/public/news/', PublicNewsDirectory.as_view(), name='public-news'),
    path('api/cms/services/publish-batch/',ServicePublishBatch.as_view(),name='cms-service-publish-batch'),
    path('api/cms/services/excel-prices/',ServiceExcelPrices.as_view(),name='cms-service-excel-prices'),
    path('api/cms/services/<uuid:pk>/publish/',ServicePublish.as_view(),name='cms-service-publish'),
    path('api/cms/services/<uuid:pk>/unpublish/',ServiceUnpublish.as_view(),name='cms-service-unpublish'),
    path('api/cms/price-revisions/',PriceRevisions.as_view(),name='cms-price-revisions'),
    path('api/cms/price-revisions/<uuid:pk>/',PriceRevisionDetail.as_view(),name='cms-price-revision-detail'),
    path('api/cms/price-revisions/<uuid:pk>/confirm/',PriceConfirm.as_view(),name='cms-price-confirm'),
    path('api/cms/services/<uuid:pk>/readiness/',ServiceReadiness.as_view(),name='cms-service-readiness'),
    path('api/cms/service-link-options/',ServiceLinkOptions.as_view(),name='cms-service-link-options'),
    path('api/cms/employee-directory/', EmployeeDirectory.as_view(), name='cms-employee-directory'),
    path('api/public/services/', PublicServices.as_view(), name='public-services'),
    path('api/cms/service-price-options/', ServicePriceOptions.as_view()),
    path('api/cms/services/', Services.as_view(), name='cms-services'),
    path('api/cms/services/<uuid:pk>/', ServiceDetail.as_view(), name='cms-service-detail'),
    path('api/cms/service-categories/', ServiceCategories.as_view(), name='cms-service-categories'),
    path('api/cms/medical-directory/readiness/',MedicalDirectoryReadiness.as_view(),name='cms-medical-directory-readiness'),
    path('api/cms/medical-centers/<uuid:pk>/published/',MedicalPublishedUnit.as_view(),name='cms-medical-center-published'),
    path('api/cms/medical-departments/<uuid:pk>/published/',MedicalPublishedDepartment.as_view(),name='cms-medical-department-published'),
    path('api/cms/medical-centers/<uuid:pk>/publish/',MedicalUnitPublish.as_view(),name='cms-medical-center-publish'),
    path('api/cms/medical-departments/<uuid:pk>/publish/',MedicalDepartmentPublish.as_view(),name='cms-medical-department-publish'),
    path('api/cms/medical-centers/',MedicalCenters.as_view(),name='cms-medical-centers'),
    path('api/cms/medical-centers/<uuid:pk>/departments/',MedicalCenterDepartments.as_view(),name='cms-center-departments'),
    path('api/cms/medical-centers/<uuid:pk>/',MedicalUnit.as_view(),name='cms-medical-center'),
    path('api/cms/medical-departments/<uuid:pk>/',MedicalDepartmentDetail.as_view(),name='cms-medical-department'),
    path('api/cms/link-options/', CmsLinkOptions.as_view(), name='cms-link-options'),
    path('api/cms/pages/<int:pk>/set-home/',CmsSetHome.as_view(),name='cms-set-home'),
    path('api/cms/pages/', CmsPages.as_view(), name='cms-pages'),
    path('api/cms/allowed-parents/', CmsAllowedParents.as_view(), name='cms-allowed-parents'),
    path('api/cms/pages/<int:pk>/', CmsPage.as_view(), name='cms-page'),
    path('api/cms/pages/<int:pk>/publish/', CmsPublish.as_view(), name='cms-publish'),
    path('api/cms/pages/<int:pk>/unpublish/', CmsUnpublish.as_view(), name='cms-unpublish'),
    path('api/public/pages/resolve/', PublicResolve.as_view(), name='public-page-resolve'),
    path('api/media/', MediaListCreate.as_view(), name='builder-media'),
    path('api/documents/', DocumentListCreate.as_view(), name='builder-documents'),
    path('api/pages/', BuilderPageList.as_view(), name='builder-pages'),
    path('api/pages/<int:pk>/', BuilderPageDetail.as_view(), name='builder-page'),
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
    path(
        'api/admin/pages/',
        views.AdminPageListCreateAPIView.as_view(),
        name='admin-page-list'
    ),
    path(
        'api/admin/pages/<int:pk>/',
        views.AdminPageDetailAPIView.as_view(),
        name='admin-page-detail'
    ),
    path(
        'api/admin/pages/<int:pk>/publish/',
        views.PagePublishAPIView.as_view(),
        name='page-publish'
    ),
]
