from rest_framework import serializers
from .models import (
    Formation, ObjectifFormation, Debouche, Programme, Module,
    OrganisationFormation, ConditionAdmission, DateImportante,
    MasterAssocie, ContactFormation, Competence, Partenaire
)


class ObjectifFormationSerializer(serializers.ModelSerializer):
    """Serializer pour les objectifs de formation"""
    
    class Meta:
        model = ObjectifFormation
        fields = ['id', 'description', 'ordre']


class DeboucheSerializer(serializers.ModelSerializer):
    """Serializer pour les débouchés"""
    
    type_debouche_display = serializers.CharField(source='get_type_debouche_display', read_only=True)
    
    class Meta:
        model = Debouche
        fields = ['id', 'type_debouche', 'type_debouche_display', 'intitule', 'description', 'ordre']


class ModuleSerializer(serializers.ModelSerializer):
    """Serializer pour les modules"""
    
    class Meta:
        model = Module
        fields = ['id', 'intitule', 'credits', 'description', 'ordre']


class ProgrammeSerializer(serializers.ModelSerializer):
    """Serializer pour les programmes avec modules"""
    
    modules = ModuleSerializer(many=True, read_only=True)
    total_credits_semestre = serializers.ReadOnlyField()
    
    class Meta:
        model = Programme
        fields = ['id', 'semestre', 'intitule_semestre', 'ordre', 'modules', 'total_credits_semestre']


class OrganisationFormationSerializer(serializers.ModelSerializer):
    """Serializer pour l'organisation de formation"""
    
    class Meta:
        model = OrganisationFormation
        fields = ['rentree', 'semestre1', 'semestre2', 'modalites']


class ConditionAdmissionSerializer(serializers.ModelSerializer):
    """Serializer pour les conditions d'admission"""
    
    class Meta:
        model = ConditionAdmission
        fields = ['id', 'niveau', 'description', 'ordre']


class DateImportanteSerializer(serializers.ModelSerializer):
    """Serializer pour les dates importantes"""
    
    class Meta:
        model = DateImportante
        fields = ['id', 'intitule', 'date', 'date_debut', 'ordre']


class MasterAssocieSerializer(serializers.ModelSerializer):
    """Serializer pour les masters associés"""
    
    class Meta:
        model = MasterAssocie
        fields = ['id', 'intitule', 'description', 'lien', 'ordre']


class ContactFormationSerializer(serializers.ModelSerializer):
    """Serializer pour les contacts de formation"""
    
    class Meta:
        model = ContactFormation
        fields = ['id', 'role', 'nom', 'email', 'telephone', 'ordre']


class CompetenceSerializer(serializers.ModelSerializer):
    """Serializer pour les compétences"""
    
    class Meta:
        model = Competence
        fields = ['id', 'description', 'ordre']


class PartenaireSerializer(serializers.ModelSerializer):
    """Serializer pour les partenaires"""
    
    class Meta:
        model = Partenaire
        fields = ['id', 'nom', 'site_web', 'logo', 'ordre']


class FormationListSerializer(serializers.ModelSerializer):
    """Serializer simplifié pour la liste des formations"""
    
    type_formation_display = serializers.CharField(source='get_type_formation_display', read_only=True)
    objectifs_count = serializers.SerializerMethodField()
    debouches_count = serializers.SerializerMethodField()
    competences_count = serializers.SerializerMethodField()
    
    # Relations de base pour la liste
    objectifs = ObjectifFormationSerializer(many=True, read_only=True)
    competences = CompetenceSerializer(many=True, read_only=True)
    
    class Meta:
        model = Formation
        fields = [
            'id', 'intitule', 'slug', 'type_formation', 'type_formation_display',
            'description', 'duree', 'mode_formation', 'niveau_sortie', 
            'image_principale', 'is_active', 'is_featured', 'ordre_affichage',
            'created_at', 'updated_at', 'objectifs', 'competences',
            'objectifs_count', 'debouches_count', 'competences_count'
        ]
    
    def get_objectifs_count(self, obj):
        return obj.objectifs.count()
    
    def get_debouches_count(self, obj):
        return obj.debouches.count()
    
    def get_competences_count(self, obj):
        return obj.competences.count()


class FormationDetailSerializer(serializers.ModelSerializer):
    """Serializer complet pour le détail d'une formation"""
    
    type_formation_display = serializers.CharField(source='get_type_formation_display', read_only=True)
    total_credits = serializers.ReadOnlyField()
    
    # Relations complètes pour le détail
    objectifs = ObjectifFormationSerializer(many=True, read_only=True)
    debouches = DeboucheSerializer(many=True, read_only=True)
    programmes = ProgrammeSerializer(many=True, read_only=True)
    organisation = OrganisationFormationSerializer(read_only=True)
    conditions_admission = ConditionAdmissionSerializer(many=True, read_only=True)
    dates_importantes = DateImportanteSerializer(many=True, read_only=True)
    masters_associes = MasterAssocieSerializer(many=True, read_only=True)
    contacts = ContactFormationSerializer(many=True, read_only=True)
    competences = CompetenceSerializer(many=True, read_only=True)
    partenaires = PartenaireSerializer(many=True, read_only=True)
    
    # Propriétés calculées
    debouches_metiers = serializers.SerializerMethodField()
    debouches_etudes = serializers.SerializerMethodField()
    
    class Meta:
        model = Formation
        fields = [
            'id', 'intitule', 'slug', 'type_formation', 'type_formation_display',
            'description', 'duree', 'mode_formation', 'niveau_sortie',
            'image_principale', 'maquette_pdf', 'is_active', 'is_featured',
            'ordre_affichage', 'created_at', 'updated_at', 'total_credits',
            'objectifs', 'debouches', 'programmes', 'organisation',
            'conditions_admission', 'dates_importantes', 'masters_associes',
            'contacts', 'competences', 'partenaires',
            'debouches_metiers', 'debouches_etudes'
        ]
    
    def get_debouches_metiers(self, obj):
        debouches = obj.debouches.filter(type_debouche='metier')
        return DeboucheSerializer(debouches, many=True).data
    
    def get_debouches_etudes(self, obj):
        debouches = obj.debouches.filter(type_debouche='etudes')
        return DeboucheSerializer(debouches, many=True).data


class FormationStatsSerializer(serializers.Serializer):
    """Serializer pour les statistiques des formations"""
    
    total_formations = serializers.IntegerField()
    total_licence = serializers.IntegerField()
    total_master = serializers.IntegerField()
    total_doctorat = serializers.IntegerField()
    total_cfc = serializers.IntegerField()
    by_type = serializers.ListField(child=serializers.DictField())


# Serializers pour les opérations CRUD sur les modèles liés

class FormationCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer pour créer/modifier une formation"""
    
    class Meta:
        model = Formation
        fields = [
            'intitule', 'type_formation', 'description', 'duree',
            'mode_formation', 'niveau_sortie', 'image_principale',
            'maquette_pdf', 'is_active', 'is_featured', 'ordre_affichage'
        ]
    
    def validate_intitule(self, value):
        if len(value) < 5:
            raise serializers.ValidationError("L'intitulé doit contenir au moins 5 caractères.")
        
        # Vérifier l'unicité par type
        formation_id = self.instance.id if self.instance else None
        if Formation.objects.filter(
            intitule=value, 
            type_formation=self.initial_data.get('type_formation')
        ).exclude(id=formation_id).exists():
            raise serializers.ValidationError("Une formation avec ce nom existe déjà pour ce type.")
        
        return value


class ObjectifFormationCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer des objectifs"""
    
    class Meta:
        model = ObjectifFormation
        fields = ['formation', 'description', 'ordre']


class DeboucheCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer des débouchés"""
    
    class Meta:
        model = Debouche
        fields = ['formation', 'type_debouche', 'intitule', 'description', 'ordre']


class ModuleCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer des modules"""
    
    class Meta:
        model = Module
        fields = ['programme', 'intitule', 'credits', 'description', 'ordre']
    
    def validate_credits(self, value):
        """Validation des crédits"""
        if value < 1 or value > 30:
            raise serializers.ValidationError("Les crédits doivent être entre 1 et 30.")
        return value


class ProgrammeCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer des programmes"""
    
    modules = ModuleCreateSerializer(many=True, required=False)
    
    class Meta:
        model = Programme
        fields = ['formation', 'semestre', 'intitule_semestre', 'ordre', 'modules']
    
    def create(self, validated_data):
        modules_data = validated_data.pop('modules', [])
        programme = Programme.objects.create(**validated_data)
        
        for module_data in modules_data:
            Module.objects.create(programme=programme, **module_data)
        
        return programme