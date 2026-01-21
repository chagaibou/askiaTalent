from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils import timezone
import random
from django.core.mail import send_mail
from django.conf import settings


class UserManager(BaseUserManager):
    """
    Manager personnalisé pour gérer la création d'utilisateurs sans username.
    """
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        """
        Crée et enregistre un utilisateur avec l'email et le mot de passe donnés.
        """
        if not email:
            raise ValueError('L\'email doit être renseigné')

        email = self.normalize_email(email)

        # Pour AbstractUser, Django s'attend à un champ username
        # On duplique l'email dans username pour éviter les erreurs
        extra_fields.setdefault('username', email)

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        """
        Crée un utilisateur normal (non-staff, non-superuser).
        """
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        extra_fields.setdefault('is_active', False)  # Désactivé jusqu'à vérification
        extra_fields.setdefault('email_verified', False)

        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password, **extra_fields):
        """
        Crée un superutilisateur.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('email_verified', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Le superutilisateur doit avoir is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Le superutilisateur doit avoir is_superuser=True.')

        return self._create_user(email, password, **extra_fields)

    # MÉTHODE MANQUANTE - AJOUTEZ CECI ↓
    def get_by_natural_key(self, username):
        """
        Récupère un utilisateur par son identifiant naturel (email).
        Cette méthode est REQUISE pour l'authentification Django.
        """
        return self.get(email=username)






class User(AbstractUser):
    email = models.EmailField(unique=True)
    # --- AJOUTEZ CETTE LIGNE ---
    objects = UserManager()
    points = models.IntegerField(default=0, verbose_name="Points de profil") #ajouter un point
    # 3. Vos champs personnalisés
    date_de_naissance = models.DateField(default=timezone.now)
    telephone = models.CharField(max_length=15, unique=True)
    lieu_de_residence = models.CharField(max_length=100)
    date_ajout = models.DateTimeField(auto_now_add=True)

    # 4. Champs pour la vérification email
    email_verified = models.BooleanField(default=False)
    email_code = models.IntegerField(null=True, blank=True)
    email_code_sent_at = models.DateTimeField(null=True, blank=True)
    reset_code = models.IntegerField(null=True, blank=True)
    reset_code_sent_at = models.DateTimeField(null=True, blank=True)

    # 5. Champs de sécurité
    login_attempts = models.IntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    # 6. Surcharge de champs existants
    is_active = models.BooleanField(default=False)  # False jusqu'à vérification email

    # 7. CONFIGURATION IMPORTANTE :
    USERNAME_FIELD = 'email'  # On utilise email pour l'authentification
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name', 'telephone']  # Inclure username ici

    class Meta:
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'

    def save(self, *args, **kwargs):
        """S'assurer que username = email si vide"""
        if not self.username and self.email:
            self.username = self.email
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email

    def get_full_name(self):
        return f'{self.first_name} {self.last_name}'

    def get_short_name(self):
        return self.first_name

    # Méthodes de sécurité
    def increment_login_attempts(self):
        self.login_attempts += 1
        if self.login_attempts >= 5:
            self.locked_until = timezone.now() + timezone.timedelta(minutes=15)
        self.save()

    def reset_login_attempts(self):
        self.login_attempts = 0
        self.locked_until = None
        self.save()

    @property
    def is_account_locked(self):
        if self.locked_until and timezone.now() < self.locked_until:
            return True
        return False

    def send_verification_email(self):
        if not self.email_code:
            self.email_code = random.randint(100000, 999999)
            self.email_code_sent_at = timezone.now()
            self.save()

        subject = 'Vérification de votre email'
        message = f'''
        Bonjour {self.first_name},

        Voici votre code de vérification : {self.email_code}

        Ce code est valable pendant 5 minutes.

        Cordialement,
        L'équipe de support
        '''

        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [self.email],
            fail_silently=False,
        )

    def verify_email(self, code):
        if (self.email_code == code and
                self.email_code_sent_at and
                (timezone.now() - self.email_code_sent_at).seconds < 300):
            self.email_verified = True
            self.is_active = True
            self.email_code = None
            self.email_code_sent_at = None
            self.save()
            return True
        return False