from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny 
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.decorators import api_view, permission_classes
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404

from .models import (
    Formation, ObjectifFormation, Debouche, Programme, Module,
    OrganisationFormation, ConditionAdmission, DateImportante,
    MasterAssocie, ContactFormation, Competence, Partenaire
)
from .serializers import (
    FormationListSerializer, FormationDetailSerializer, FormationCreateUpdateSerializer,
    FormationStatsSerializer, ObjectifFormationSerializer, ObjectifFormationCreateSerializer,
    DeboucheSerializer, DeboucheCreateSerializer, ProgrammeSerializer, ProgrammeCreateSerializer,
    ModuleSerializer, ModuleCreateSerializer, OrganisationFormationSerializer,
    ConditionAdmissionSerializer, DateImportanteSerializer, MasterAssocieSerializer,
    ContactFormationSerializer, CompetenceSerializer, PartenaireSerializer
)


class StandardResultsSetPagination(PageNumberPagination):
    """Pagination personnalisée"""
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class FormationFilter:
    """Classe pour les filtres personnalisés"""
    @staticmethod
    def filter_by_type(queryset, name, value):
        if value:
            return queryset.filter(type_formation=value)
        return queryset


class FormationViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des formations
    - GET /api/formations/ : Liste des formations
    - POST /api/formations/ : Créer une formation
    - GET /api/formations/{id}/ : Détail d'une formation
    - PUT/PATCH /api/formations/{id}/ : Modifier une formation
    - DELETE /api/formations/{id}/ : Supprimer une formation
    """
    queryset = Formation.objects.all()
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['type_formation', 'is_active', 'is_featured']
    search_fields = ['intitule', 'description']
    ordering_fields = ['created_at', 'updated_at', 'ordre_affichage', 'intitule']
    ordering = ['type_formation', 'ordre_affichage']
    lookup_field = 'slug'

    def get_serializer_class(self):
        """Retourne le bon serializer selon l'action"""
        if self.action == 'list':
            return FormationListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return FormationCreateUpdateSerializer
        return FormationDetailSerializer

    def get_queryset(self):
        """Optimise les requêtes selon l'action"""
        if self.action == 'list':
            return Formation.objects.with_basic_related().filter(is_active=True)
        elif self.action == 'retrieve':
            return Formation.objects.with_related_data()
        return Formation.objects.all()

    def get_permissions(self):
        """
        Permissions selon l'action
        Pour une API publique complète (lecture et écriture)
         """
        permission_classes = [AllowAny]
        return [permission() for permission in permission_classes]

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Endpoint pour les statistiques des formations"""
        formations = Formation.objects.all()
        
        stats = {
            'total_formations': formations.count(),
            'total_licence': formations.filter(type_formation='licence').count(),
            'total_master': formations.filter(type_formation='master').count(),
            'total_doctorat': formations.filter(type_formation='doctorat').count(),
            'total_cfc': formations.filter(type_formation='cfc').count(),
            'by_type': list(Formation.objects.get_stats())
        }
        
        serializer = FormationStatsSerializer(stats)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Endpoint pour les formations mises en avant"""
        featured_formations = Formation.objects.filter(
            is_featured=True, is_active=True
        ).with_basic_related()
        
        serializer = FormationListSerializer(featured_formations, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_type(self, request):
        """Endpoint pour filtrer par type avec slug"""
        type_formation = request.query_params.get('type', None)
        if not type_formation:
            return Response(
                {'error': 'Le paramètre type est requis'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        formations = Formation.objects.by_type(type_formation).filter(
            is_active=True
        ).with_basic_related()
        
        page = self.paginate_queryset(formations)
        if page is not None:
            serializer = FormationListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = FormationListSerializer(formations, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def programmes_complets(self, request, slug=None):
        """Endpoint pour récupérer tous les programmes avec modules d'une formation"""
        formation = self.get_object()
        programmes = formation.programmes.prefetch_related('modules').all()
        serializer = ProgrammeSerializer(programmes, many=True)
        return Response(serializer.data)


class ObjectifFormationViewSet(viewsets.ModelViewSet):
    """ViewSet pour les objectifs de formation"""
    serializer_class = ObjectifFormationSerializer
   
    permission_classes = [AllowAny] 
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['formation']
    ordering = ['ordre']

    def get_queryset(self):
        return ObjectifFormation.objects.select_related('formation')

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ObjectifFormationCreateSerializer
        return ObjectifFormationSerializer


class DeboucheViewSet(viewsets.ModelViewSet):
    """ViewSet pour les débouchés"""
    serializer_class = DeboucheSerializer
   
    permission_classes = [AllowAny] 
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['formation', 'type_debouche']
    ordering = ['type_debouche', 'ordre']

    def get_queryset(self):
        return Debouche.objects.select_related('formation')

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return DeboucheCreateSerializer
        return DeboucheSerializer

    @action(detail=False, methods=['get'])
    def by_formation_and_type(self, request):
        """Récupérer les débouchés par formation et type"""
        formation_id = request.query_params.get('formation')
        type_debouche = request.query_params.get('type')
        
        if not formation_id:
            return Response(
                {'error': 'Le paramètre formation est requis'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        queryset = self.get_queryset().filter(formation_id=formation_id)
        if type_debouche:
            queryset = queryset.filter(type_debouche=type_debouche)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class ProgrammeViewSet(viewsets.ModelViewSet):
    """ViewSet pour les programmes"""
    serializer_class = ProgrammeSerializer
   
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['formation']
    ordering = ['formation', 'ordre']

    def get_queryset(self):
        return Programme.objects.select_related('formation').prefetch_related('modules')

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ProgrammeCreateSerializer
        return ProgrammeSerializer


class ModuleViewSet(viewsets.ModelViewSet):
    """ViewSet pour les modules"""
    serializer_class = ModuleSerializer
   
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['programme']
    ordering = ['programme', 'ordre']

    def get_queryset(self):
        return Module.objects.select_related('programme__formation')

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ModuleCreateSerializer
        return ModuleSerializer


class OrganisationFormationViewSet(viewsets.ModelViewSet):
    """ViewSet pour l'organisation des formations"""
    queryset = OrganisationFormation.objects.select_related('formation')
    serializer_class = OrganisationFormationSerializer
   
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['formation']


class ConditionAdmissionViewSet(viewsets.ModelViewSet):
    """ViewSet pour les conditions d'admission"""
    queryset = ConditionAdmission.objects.select_related('formation')
    serializer_class = ConditionAdmissionSerializer
   
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['formation']
    ordering = ['formation', 'ordre']


class DateImportanteViewSet(viewsets.ModelViewSet):
    """ViewSet pour les dates importantes"""
    queryset = DateImportante.objects.select_related('formation')
    serializer_class = DateImportanteSerializer
   
    permission_classes = [AllowAny] 
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['formation']
    ordering = ['formation', 'date_debut', 'ordre']


class MasterAssocieViewSet(viewsets.ModelViewSet):
    """ViewSet pour les masters associés"""
    queryset = MasterAssocie.objects.select_related('formation')
    serializer_class = MasterAssocieSerializer
   
    permission_classes = [AllowAny] 
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['formation']
    ordering = ['formation', 'ordre']


class ContactFormationViewSet(viewsets.ModelViewSet):
    """ViewSet pour les contacts de formation"""
    queryset = ContactFormation.objects.select_related('formation')
    serializer_class = ContactFormationSerializer
   
    permission_classes = [AllowAny] 
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['formation']
    ordering = ['formation', 'ordre']


class CompetenceViewSet(viewsets.ModelViewSet):
    """ViewSet pour les compétences"""
    queryset = Competence.objects.select_related('formation')
    serializer_class = CompetenceSerializer
   
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['formation']
    ordering = ['ordre']


class PartenaireViewSet(viewsets.ModelViewSet):
    """ViewSet pour les partenaires"""
    queryset = Partenaire.objects.select_related('formation')
    serializer_class = PartenaireSerializer
   
    permission_classes = [AllowAny] 
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['formation']
    ordering = ['ordre']




@api_view(['GET'])
@permission_classes([AllowAny])
def formation_search(request):
    """
    Recherche avancée dans les formations
    Paramètres: q (requête), type (type de formation), limit (nombre max de résultats)
    """
    query = request.GET.get('q', '')
    formation_type = request.GET.get('type', '')
    limit = request.GET.get('limit', 20)
    
    try:
        limit = int(limit)
        if limit > 100:
            limit = 100
    except ValueError:
        limit = 20
    
    formations = Formation.objects.filter(is_active=True).with_basic_related()
    
    if query:
        formations = formations.search(query)
    
    if formation_type:
        formations = formations.filter(type_formation=formation_type)
    
    formations = formations[:limit]
    
    serializer = FormationListSerializer(formations, many=True)
    return Response({
        'results': serializer.data,
        'count': len(serializer.data),
        'query': query,
        'type_filter': formation_type
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def formation_types(request):
    """Retourne la liste des types de formations disponibles"""
    types = Formation.TYPE_CHOICES
    return Response([
        {'value': choice[0], 'label': choice[1]} 
        for choice in types
    ])