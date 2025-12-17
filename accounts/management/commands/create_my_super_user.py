# accounts/management/commands/create_my_super_user.py
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = 'Create a superuser with all required fields'

    def handle(self, *args, **kwargs):
        User = get_user_model()

        print("\n=== Création d'un superutilisateur ===\n")

        email = input("Email: ").strip()
        password = input("Password: ").strip()
        first_name = input("First Name: ").strip()
        last_name = input("Last Name: ").strip()
        telephone = input("Téléphone: ").strip()
        date_de_naissance = input("Date de Naissance (YYYY-MM-DD): ").strip()
        lieu_de_residence = input("Lieu de Résidence: ").strip()

        # Validation
        if not all([email, password, first_name, last_name, telephone,
                    date_de_naissance, lieu_de_residence]):
            self.stderr.write(self.style.ERROR('Tous les champs sont obligatoires'))
            return

        try:
            # Utilisez create_superuser avec tous les champs requis
            user = User.objects.create_superuser(
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                telephone=telephone,
                date_de_naissance=date_de_naissance,
                lieu_de_residence=lieu_de_residence,
            )

            self.stdout.write(
                self.style.SUCCESS(f'\n✅ Superutilisateur "{email}" créé avec succès !')
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f'   Actif: {user.is_active}, Staff: {user.is_staff}, Superuser: {user.is_superuser}')
            )

        except Exception as e:
            self.stderr.write(
                self.style.ERROR(f'\n❌ Erreur lors de la création: {e}')
            )