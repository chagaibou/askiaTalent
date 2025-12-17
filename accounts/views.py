from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters
from django.db import transaction
from django.conf import settings
import random
from .models import User
from .forms import RegisterForm, LoginForm, EmailVerificationForm, PasswordResetForm, NewPasswordForm


def home(request):
    return render(request, 'accounts/home.html')


@csrf_protect
def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Créer l'utilisateur avec is_active=False
                    user = form.save(commit=False)
                    user.is_active = False  # Désactivé jusqu'à vérification email
                    user.email_code = random.randint(100000, 999999)
                    user.email_code_sent_at = timezone.now()
                    user.set_password(form.cleaned_data['password1'])
                    user.save()

                    # Envoyer l'email de vérification
                    send_verification_email(user)

                    messages.success(request, 'Inscription réussie ! Veuillez vérifier votre email.')
                    return redirect('verify_email', user_id=user.id)
            except Exception as e:
                messages.error(request, f'Une erreur est survenue: {str(e)}')
        else:
            messages.error(request, 'Veuillez corriger les erreurs ci-dessous.')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


def verify_email_view(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if user.email_verified:
        messages.info(request, 'Votre email est déjà vérifié.')
        return redirect('login')

    if request.method == 'POST':
        form = EmailVerificationForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']

            # Vérifier le code et sa validité (5 minutes)
            if (user.email_code == code and
                    user.email_code_sent_at and
                    (timezone.now() - user.email_code_sent_at).seconds < 300):

                user.email_verified = True
                user.is_active = True
                user.email_code = None
                user.email_code_sent_at = None
                user.save()

                messages.success(request, 'Email vérifié avec succès ! Vous pouvez maintenant vous connecter.')
                return redirect('login')
            else:
                messages.error(request, 'Code invalide ou expiré.')
    else:
        form = EmailVerificationForm()

    return render(request, 'accounts/verify_email.html', {
        'form': form,
        'user_id': user_id,
        'email': user.email[:3] + '***' + user.email[user.email.find('@'):]
    })


def resend_verification(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = User.objects.get(email=email)
            if not user.email_verified:
                user.email_code = random.randint(100000, 999999)
                user.email_code_sent_at = timezone.now()
                user.save()

                send_verification_email(user)
                messages.success(request, 'Un nouveau code a été envoyé à votre email.')
            else:
                messages.info(request, 'Votre email est déjà vérifié.')
        except User.DoesNotExist:
            messages.error(request, 'Email non trouvé.')

    return render(request, 'accounts/resend_verification.html')


@csrf_protect
@sensitive_post_parameters('password')
def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']

            user = authenticate(request, email=email, password=password)

            if user is not None:
                if not user.email_verified:
                    messages.error(request, 'Veuillez vérifier votre email avant de vous connecter.')
                    return redirect('verify_email', user_id=user.id)

                if not user.is_active:
                    messages.error(request, 'Votre compte est désactivé.')
                    return render(request, 'accounts/login.html', {'form': form})

                login(request, user)

                # Sécurité : régénérer la session après connexion
                request.session.cycle_key()

                # Vérifier s'il y a une URL de redirection
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)

                messages.success(request, f'Bienvenue {user.first_name}!')
                return redirect('home')
            else:
                messages.error(request, 'Email ou mot de passe incorrect.')
        else:
            messages.error(request, 'Veuillez corriger les erreurs ci-dessous.')
    else:
        form = LoginForm()

    return render(request, 'accounts/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'Vous avez été déconnecté.')
    return redirect('home')




def forgot_password_view(request):
    if request.method == 'POST':
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
                # Générer un code de réinitialisation
                user.reset_code = random.randint(100000, 999999)
                user.reset_code_sent_at = timezone.now()
                user.save()

                # Envoyer l'email
                send_reset_email(user)

                messages.success(request, 'Un code de réinitialisation a été envoyé à votre email.')
                return redirect('reset_password', user_id=user.id)
            except User.DoesNotExist:
                messages.error(request, 'Email non trouvé.')
    else:
        form = PasswordResetForm()

    return render(request, 'accounts/forgot_password.html', {'form': form})


def reset_password_view(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        form = NewPasswordForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            new_password = form.cleaned_data['new_password1']

            # Vérifier le code et sa validité (15 minutes)
            if (user.reset_code == code and
                    user.reset_code_sent_at and
                    (timezone.now() - user.reset_code_sent_at).seconds < 900):

                user.set_password(new_password)
                user.reset_code = None
                user.reset_code_sent_at = None
                user.save()

                messages.success(request, 'Mot de passe réinitialisé avec succès !')
                return redirect('login')
            else:
                messages.error(request, 'Code invalide ou expiré.')
    else:
        form = NewPasswordForm()

    return render(request, 'accounts/reset_password.html', {'form': form, 'user_id': user_id})


# Fonctions d'envoi d'emails
def send_verification_email(user):
    subject = 'Vérification de votre email'
    message = f'''
    Bonjour {user.first_name},

    Merci de vous être inscrit. Voici votre code de vérification :

    {user.email_code}

    Ce code est valable pendant 5 minutes.

    Si vous n'avez pas créé de compte, veuillez ignorer cet email.

    Cordialement,
    L'équipe de support
    '''
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )


def send_reset_email(user):
    subject = 'Réinitialisation de votre mot de passe'
    message = f'''
    Bonjour {user.first_name},

    Vous avez demandé à réinitialiser votre mot de passe. Voici votre code :

    {user.reset_code}

    Ce code est valable pendant 15 minutes.

    Si vous n'avez pas fait cette demande, veuillez ignorer cet email.

    Cordialement,
    L'équipe de support
    '''
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )