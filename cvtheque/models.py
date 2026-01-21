from django.db import models
from accounts.models import User
from . import choices



class ExperiencesProfessionnelles(models.Model):

    candidat = models.ForeignKey(User, on_delete=models.CASCADE,related_name='experiences')  # Lien avec le modèle Candidat
    datedebut = models.DateField()
    datefin = models.DateField()
    organisation = models.CharField(max_length=255)
    type_experience = models.CharField(max_length=255,choices=choices.EXPERIENCES_CHOICES)
    poste = models.CharField(max_length=255)

    attestation = models.FileField(upload_to='media/')

    def __str__(self):
        return f'{self.candidat} au poste de {self.poste}'
class Formation(models.Model):

    BAC1='BAC+1'
    BAC2='BAC+2'
    BAC3='BAC+3'
    BAC4='BAC+4'
    BAC5='BAC+5'
    BAC6='BAC+6'
    BAC7='BAC+7'
    BAC8='BAC+8'
    DEGRE_CHOICES = (
        (BAC1,'BAC+1'),
        (BAC2,'BAC+2'),
        (BAC3,'BAC+3'),
        (BAC4,'BAC+4'),
        (BAC5,'BAC+5'),
        (BAC6,'BAC+6'),
        (BAC7,'BAC+7'),
        (BAC8,'BAC+8'),
    )
    candidat = models.ForeignKey(User, on_delete=models.CASCADE, related_name='formations') # Lien avec le modèle Candidat
    datedebut = models.DateField()
    datefin = models.DateField()
    universite_institution = models.CharField(max_length=100)
    niveau_degre = models.CharField(max_length=100,choices=choices.DEGRE_CHOICES)
    formation = models.CharField(max_length=100)
    diplome_attestation = models.FileField(upload_to='media/')
    
    def __str__(self):
        return self.formation

class Competence(models.Model):
    # On ajoute related_name='competences'
    candidat = models.ForeignKey(User, on_delete=models.CASCADE, related_name='competences')
    competence = models.CharField(max_length=100)
    type_competence = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return self.competence

class Langue(models.Model):
    DEBUTANT = 'Débutant'
    INTERMEDIAIRE = 'Intermediaire'
    AVANCE = 'avancé'

    NIVEAU_MAITRISE_CHOICES = (
        (DEBUTANT, 'Débutant'),
        (INTERMEDIAIRE, 'Intermediaire'),
        (AVANCE, 'avancé')
    )
    # On ajoute related_name='langues'
    candidat = models.ForeignKey(User, on_delete=models.CASCADE, related_name='langues')  # Lien avec le modèle Candidat
    langue_parlee = models.CharField(max_length=100)
    niveau_maitrise = models.CharField(max_length=50,choices=choices.NIVEAU_MAITRISE_CHOICES)

    def __str__(self):
        return self.langue_parlee