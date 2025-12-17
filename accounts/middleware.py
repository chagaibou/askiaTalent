from django.shortcuts import redirect
from django.utils import timezone
from django.contrib import messages
from django.shortcuts import redirect
from .models import User


class SecurityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            user = request.user
            # Vérifier si le compte est verrouillé
            if user.is_account_locked:
                messages.error(request, "Votre compte est temporairement verrouillé.")
                return redirect('logout')

        response = self.get_response(request)
        return response