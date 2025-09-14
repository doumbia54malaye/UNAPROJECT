from django.db import models
from django.utils.text import slugify
from django.urls import reverse
from django.db.models import Q
from django.db.models import Count
from django.contrib.postgres.search import SearchVector
from django.contrib.postgres.search import SearchVector

class FormationQuerySet(models.QuerySet):
    """QuerySet personnalisé pour Formation avec méthodes d'optimisation"""
    
    def with_related_data(self):
        """Optimise les requêtes en préchargeant toutes les données liées"""
        return self.prefetch_related(
            'objectifs',
            'debouches',
            'programmes__modules',
            'organisations',
            'conditions_admission',
            'dates_importantes',
            'masters_associes',
            'contacts',
            'competences',
            'partenaires'
        )
    
    def with_basic_related(self):
        """Précharge uniquement les relations de base pour les listes"""
        return self.prefetch_related('objectifs', 'debouches', 'competences')
    
    def by_type(self, type_formation):
        """Filtre par type de formation"""
        return self.filter(type_formation=type_formation)
    
    def search(self, query):
        """Recherche dans les formations"""
        if not query:
            return self
        return self.filter(
            Q(intitule__icontains=query) |
            Q(description__icontains=query) |
            Q(objectifs__description__icontains=query) |
            Q(debouches__intitule__icontains=query)
        ).distinct()


class FormationManager(models.Manager):
    """Manager personnalisé pour Formation"""
    
    def get_queryset(self):
        return FormationQuerySet(self.model, using=self._db)
    
    def with_related_data(self):
        return self.get_queryset().with_related_data()
    
    def with_basic_related(self):
        return self.get_queryset().with_basic_related()
    
    def by_type(self, type_formation):
        return self.get_queryset().by_type(type_formation)
    
    def search(self, query):
        return self.get_queryset().search(query)
    
    def get_stats(self):
        """Retourne les statistiques des formations"""
        
        return self.get_queryset().values('type_formation').annotate(
            count=Count('id')
        ).order_by('type_formation')


class Formation(models.Model):
    TYPE_CHOICES = [
        ('licence', 'Licence'),
        ('master', 'Master'),
        ('doctorat', 'Doctorat'),
        ('cfc', 'Formation Continue'),
    ]

    intitule = models.CharField(max_length=200, verbose_name="Intitulé de la formation", db_index=True)
    slug = models.SlugField(max_length=200, unique=True, blank=True, db_index=True)
    type_formation = models.CharField(
        max_length=20, 
        choices=TYPE_CHOICES, 
        verbose_name="Type de formation",
        db_index=True  # Index ajouté pour les filtres fréquents
    )
    description = models.TextField(verbose_name="Description générale")
    duree = models.CharField(max_length=50, verbose_name="Durée de la formation")
    mode_formation = models.CharField(max_length=100, default="Présentiel", verbose_name="Mode de formation")
    niveau_sortie = models.CharField(max_length=100, verbose_name="Niveau de sortie")
    image_principale = models.ImageField(upload_to='formations/', verbose_name="Image principale")
    maquette_pdf = models.FileField(upload_to='maquettes/', verbose_name="Maquette PDF", blank=True, null=True)
    
    # Champ pour l'ordre d'affichage global
    ordre_affichage = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")
    
    # Champs pour SEO et visibilité
    is_active = models.BooleanField(default=True, verbose_name="Formation active")
    is_featured = models.BooleanField(default=False, verbose_name="Formation mise en avant")
    
    # Métadonnées avec index pour les performances
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    # Manager personnalisé
    objects = FormationManager()

    class Meta:
        verbose_name = "Formation"
        verbose_name_plural = "Formations"
        ordering = ['type_formation', 'ordre_affichage', 'intitule']
        indexes = [
            models.Index(fields=['type_formation', 'is_active']),
            models.Index(fields=['is_featured', 'created_at']),
        ]

    def __str__(self):
        return f"{self.get_type_formation_display()} en {self.intitule}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.type_formation}-{self.intitule}")
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('formation_detail', kwargs={'slug': self.slug})
    
    def get_search_vector(self):
        """Pour une recherche full-text plus performante"""
       
        return SearchVector('intitule', 'description')
    
    @property
    def can_be_deleted(self):
        """Vérifie si la formation peut être supprimée"""
        return not self.programmes.exists()
    
    @property
    def total_credits(self):
        """Calcule le total des crédits de la formation"""
        return sum(
            module.credits 
            for programme in self.programmes.all() 
            for module in programme.modules.all()
        )
    
    
    @property
    def debouches_metiers(self):
        """Retourne les débouchés de type métier"""
        return self.debouches.filter(type_debouche='metier')
    
    @property
    def debouches_etudes(self):
        """Retourne les débouchés de type poursuite d'études"""
        return self.debouches.filter(type_debouche='etudes')


class ObjectifFormation(models.Model):
    formation = models.ForeignKey(Formation, on_delete=models.CASCADE, related_name='objectifs')
    description = models.CharField(max_length=255, verbose_name="Objectif")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")

    class Meta:
        verbose_name = "Objectif de formation"
        verbose_name_plural = "Objectifs de formation"
        ordering = ['ordre']
        indexes = [
            models.Index(fields=['formation', 'ordre']),
        ]

    def __str__(self):
        return f"Objectif {self.ordre} - {self.formation}"


class Debouche(models.Model):
    TYPE_DEBOUCHE = [
        ('metier', 'Métier'),
        ('etudes', 'Poursuite d\'études'),
    ]

    formation = models.ForeignKey(Formation, on_delete=models.CASCADE, related_name='debouches')
    type_debouche = models.CharField(
        max_length=20, 
        choices=TYPE_DEBOUCHE, 
        verbose_name="Type de débouché",
        db_index=True  # Index pour les filtres par type
    )
    intitule = models.CharField(max_length=200, verbose_name="Intitulé")
    description = models.TextField(blank=True, verbose_name="Description")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")

    class Meta:
        verbose_name = "Débouché"
        verbose_name_plural = "Débouchés"
        ordering = ['type_debouche', 'ordre']
        indexes = [
            models.Index(fields=['formation', 'type_debouche', 'ordre']),
        ]

    def __str__(self):
        return f"{self.get_type_debouche_display()} - {self.intitule}"


class Programme(models.Model):
    formation = models.ForeignKey(Formation, on_delete=models.CASCADE, related_name='programmes')
    semestre = models.CharField(max_length=100, verbose_name="Semestre")
    intitule_semestre = models.CharField(max_length=200, verbose_name="Intitulé du semestre", blank=True, null=True)
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")

    class Meta:
        verbose_name = "Programme"
        verbose_name_plural = "Programmes"
        ordering = ['formation', 'ordre']
        indexes = [
            models.Index(fields=['formation', 'ordre']),
        ]

    def __str__(self):
        return f"{self.formation} - {self.semestre}"    
    @property
    def total_credits_semestre(self):
        """Calcule le total des crédits du semestre"""
        return sum(module.credits for module in self.modules.all())


class Module(models.Model):
    programme = models.ForeignKey(Programme, on_delete=models.CASCADE, related_name='modules')
    intitule = models.CharField(max_length=200, verbose_name="Intitulé du module")
    credits = models.PositiveIntegerField(default=6, verbose_name="Nombre de crédits")
    description = models.TextField(blank=True, verbose_name="Description")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")

    class Meta:
        verbose_name = "Module"
        verbose_name_plural = "Modules"
        ordering = ['programme', 'ordre']
        indexes = [
            models.Index(fields=['programme', 'ordre']),
        ]

    def __str__(self):
        return f"{self.programme} - {self.intitule}"


class OrganisationFormation(models.Model):
    formation = models.OneToOneField(  # Changed to OneToOneField pour optimiser
        Formation, 
        on_delete=models.CASCADE, 
        related_name='organisation'  # Changé de 'organisations' à 'organisation'
    )
    rentree = models.CharField(max_length=100, verbose_name="Période de rentrée")
    semestre1 = models.CharField(max_length=100, verbose_name="Période semestre 1")
    semestre2 = models.CharField(max_length=100, verbose_name="Période semestre 2")
    modalites = models.TextField(verbose_name="Modalités pédagogiques")

    class Meta:
        verbose_name = "Organisation de formation"
        verbose_name_plural = "Organisations de formation"

    def __str__(self):
        return f"Organisation - {self.formation}"


class ConditionAdmission(models.Model):
    formation = models.ForeignKey(Formation, on_delete=models.CASCADE, related_name='conditions_admission')
    niveau = models.CharField(max_length=100, verbose_name="Niveau d'admission")
    description = models.TextField(verbose_name="Conditions")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")  # Ajouté

    class Meta:
        verbose_name = "Condition d'admission"
        verbose_name_plural = "Conditions d'admission"
        ordering = ['formation', 'ordre']  # Modifié
        indexes = [
            models.Index(fields=['formation', 'ordre']),
        ]

    def __str__(self):
        return f"Admission {self.niveau} - {self.formation}"


class DateImportante(models.Model):
    formation = models.ForeignKey(Formation, on_delete=models.CASCADE, related_name='dates_importantes')
    intitule = models.CharField(max_length=200, verbose_name="Événement")
    date = models.CharField(max_length=100, verbose_name="Date ou période")
    # Optionnel : ajouter une vraie date pour le tri
    date_debut = models.DateField(blank=True, null=True, verbose_name="Date de début")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")

    class Meta:
        verbose_name = "Date importante"
        verbose_name_plural = "Dates importantes"
        ordering = ['formation', 'date_debut', 'ordre']  # Modifié
        indexes = [
            models.Index(fields=['formation', 'date_debut', 'ordre']),
        ]

    def __str__(self):
        return f"{self.intitule} - {self.formation}"


class MasterAssocie(models.Model):
    formation = models.ForeignKey(Formation, on_delete=models.CASCADE, related_name='masters_associes')
    intitule = models.CharField(max_length=200, verbose_name="Intitulé du master")
    description = models.TextField(blank=True, verbose_name="Description")
    lien = models.URLField(blank=True, verbose_name="Lien vers la formation")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")

    class Meta:
        verbose_name = "Master associé"
        verbose_name_plural = "Masters associés"
        ordering = ['formation', 'ordre']
        indexes = [
            models.Index(fields=['formation', 'ordre']),
        ]

    def __str__(self):
        return f"Master associé - {self.intitule}"


class ContactFormation(models.Model):
    formation = models.ForeignKey(Formation, on_delete=models.CASCADE, related_name='contacts')
    role = models.CharField(max_length=100, verbose_name="Rôle")
    nom = models.CharField(max_length=200, verbose_name="Nom")
    email = models.EmailField(verbose_name="Email")
    telephone = models.CharField(max_length=50, blank=True, verbose_name="Téléphone")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")  # Ajouté

    class Meta:
        verbose_name = "Contact formation"
        verbose_name_plural = "Contacts formation"
        ordering = ['formation', 'ordre']  # Ajouté
        indexes = [
            models.Index(fields=['formation', 'ordre']),
        ]

    def __str__(self):
        return f"{self.role} - {self.nom}"


class Competence(models.Model):
    formation = models.ForeignKey(Formation, on_delete=models.CASCADE, related_name='competences')
    description = models.CharField(max_length=255, verbose_name="Compétence")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")

    class Meta:
        verbose_name = "Compétence"
        verbose_name_plural = "Compétences"
        ordering = ['ordre']
        indexes = [
            models.Index(fields=['formation', 'ordre']),
        ]

    def __str__(self):
        return f"{self.formation} - {self.description}"


class Partenaire(models.Model):
    formation = models.ForeignKey(Formation, on_delete=models.CASCADE, related_name='partenaires')
    nom = models.CharField(max_length=255, verbose_name="Nom du partenaire")
    site_web = models.URLField(blank=True, null=True, verbose_name="Site web (optionnel)")
    logo = models.ImageField(upload_to='partenaires/', blank=True, null=True, verbose_name="Logo")  # Ajouté
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")

    class Meta:
        verbose_name = "Partenaire"
        verbose_name_plural = "Partenaires"
        ordering = ['ordre']
        indexes = [
            models.Index(fields=['formation', 'ordre']),
        ]

    def __str__(self):
        return f"{self.nom} ({self.formation})"