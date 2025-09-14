# urls.py du projet principal

from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from formation.views import (
    FormationViewSet, ObjectifFormationViewSet, DeboucheViewSet, ProgrammeViewSet,
    ModuleViewSet, OrganisationFormationViewSet, ConditionAdmissionViewSet,
    DateImportanteViewSet, MasterAssocieViewSet, ContactFormationViewSet,
    CompetenceViewSet, PartenaireViewSet,
    formation_search, formation_types
)

from django.conf import settings
from django.conf.urls.static import static

router = DefaultRouter()
router.register(r'formations', FormationViewSet, basename="formation")
router.register(r'objectifs', ObjectifFormationViewSet, basename="objectif")
router.register(r'debouches', DeboucheViewSet, basename="debouche")
router.register(r'programmes', ProgrammeViewSet, basename='programme')
router.register(r'modules', ModuleViewSet, basename='module')
router.register(r'organisations', OrganisationFormationViewSet, basename='organisation')
router.register(r'conditions-admission', ConditionAdmissionViewSet, basename='condition-admission')
router.register(r'dates-importantes', DateImportanteViewSet, basename='date-importante')
router.register(r'masters-associes', MasterAssocieViewSet, basename='master-associe')
router.register(r'contacts', ContactFormationViewSet, basename='contact')
router.register(r'competences', CompetenceViewSet, basename='competence')
router.register(r'partenaires', PartenaireViewSet, basename='partenaire')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/search/', formation_search, name='formation_search'),
    path('api/formation-types/', formation_types, name='formation_types'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)