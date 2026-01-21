from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import get_user_model
from . import forms,choices
from . import models as cvtheque_models
import accounts.models as authentication_models
from django.core.mail import send_mail
from django.http import HttpResponse, JsonResponse
from .decorators import superuser_required
from django.db.models import Q, Count



# Nouveaux imports
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from docx import Document
from django.utils.text import slugify

User = get_user_model()

# ... (tes autres vues existantes) ...


@login_required
def download_cv(request, candidat_id):
    """
    Génère un fichier .docx pour le candidat identifié par candidat_id et
    le renvoie en téléchargement.
    """
    candidat = get_object_or_404(User, id=candidat_id)

    # Créer le document Word
    doc = Document()

    # Titre avec nom
    full_name = f"{candidat.first_name or ''} {candidat.last_name or ''}".strip()
    doc.add_heading(full_name or candidat.email or "Candidat", level=1)

    # Coordonnées
    contact_para = doc.add_paragraph()
    contact_para.add_run("Email: ").bold = True
    contact_para.add_run(candidat.email or "")
    # Si tu as d'autres champs (tel, adresse) les ajouter ici
    doc.add_paragraph(" ")

    # Section Compétences
    doc.add_heading("Compétences", level=2)
    competences = candidat.competences.all()
    if competences.exists():
        for comp in competences:
            line = f"- {comp.competence}"
            if getattr(comp, "type_competence", None):
                line += f" ({comp.type_competence})"
            doc.add_paragraph(line, style='List Bullet')
    else:
        doc.add_paragraph("Aucune compétence renseignée.")

    doc.add_paragraph(" ")

    # Section Langues
    doc.add_heading("Langues", level=2)
    langues = candidat.langues.all()
    if langues.exists():
        for l in langues:
            lvl = f" — {l.niveau_maitrise}" if getattr(l, "niveau_maitrise", None) else ""
            doc.add_paragraph(f"- {l.langue_parlee}{lvl}", style='List Bullet')
    else:
        doc.add_paragraph("Aucune langue renseignée.")

    doc.add_paragraph(" ")

    # Section Expériences professionnelles
    doc.add_heading("Expériences professionnelles", level=2)
    experiences = candidat.experiences.all()
    if experiences.exists():
        for e in experiences:
            # On formate une ligne par expérience ; ajouter dates si présents dans le modèle
            parts = []
            if getattr(e, "poste", None):
                parts.append(f"{e.poste}")
            if getattr(e, "organisation", None):
                parts.append(f" — {e.organisation}")
            if getattr(e, "type_experience", None):
                parts.append(f" ({e.type_experience})")
            doc.add_paragraph("".join(parts), style='List Bullet')
    else:
        doc.add_paragraph("Aucune expérience renseignée.")

    doc.add_paragraph(" ")

    # Section Formations
    doc.add_heading("Formations", level=2)
    formations = candidat.formations.all()
    if formations.exists():
        for f in formations:
            parts = []
            if getattr(f, "formation", None):
                parts.append(f.formation)
            if getattr(f, "universite_institution", None):
                parts.append(f" — {f.universite_institution}")
            doc.add_paragraph("".join(parts), style='List Bullet')
    else:
        doc.add_paragraph("Aucune formation renseignée.")
    # Sauvegarde en mémoire
    bio = BytesIO()
    doc.save(bio)
    bio.seek(0)

    filename = f"CV_{slugify(full_name or candidat.email)}.docx"
    response = HttpResponse(
        bio.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response

@login_required
def download_selected_cvs(request):
    """
    Génère un zip contenant plusieurs CVs. Attente d'un paramètre GET 'ids',
    ex: /cv/download_selected/?ids=12,15,20
    """
    ids = request.GET.get("ids", "")
    if not ids:
        return HttpResponse("Aucun id fourni.", status=400)

    id_list = [i for i in ids.split(",") if i.isdigit()]
    users = User.objects.filter(id__in=id_list).prefetch_related('competences', 'langues', 'experiences', 'formations')

    if not users.exists():
        return HttpResponse("Aucun candidat trouvé pour ces ids.", status=404)

    zip_bio = BytesIO()
    with ZipFile(zip_bio, "w", ZIP_DEFLATED) as zipf:
        for u in users:
            # Génère un docx pour chaque candidat (même logique que download_cv)
            doc = Document()
            full_name = f"{u.first_name or ''} {u.last_name or ''}".strip()
            doc.add_heading(full_name or u.email or "Candidat", level=1)
            doc.add_paragraph(f"Email: {u.email or ''}")
            doc.add_paragraph(" ")

            doc.add_heading("Compétences", level=2)
            comps = u.competences.all()
            if comps.exists():
                for comp in comps:
                    line = f"- {comp.competence}"
                    if getattr(comp, "type_competence", None):
                        line += f" ({comp.type_competence})"
                    doc.add_paragraph(line, style='List Bullet')
            else:
                doc.add_paragraph("Aucune compétence renseignée.")
            doc.add_paragraph(" ")

            doc.add_heading("Langues", level=2)
            langs = u.langues.all()
            if langs.exists():
                for l in langs:
                    lvl = f" — {l.niveau_maitrise}" if getattr(l, "niveau_maitrise", None) else ""
                    doc.add_paragraph(f"- {l.langue_parlee}{lvl}", style='List Bullet')
            else:
                doc.add_paragraph("Aucune langue renseignée.")
            doc.add_paragraph(" ")
            doc.add_heading("Expériences professionnelles", level=2)
            exps = u.experiences.all()
            if exps.exists():
                for e in exps:
                    parts = []
                    if getattr(e, "poste", None):
                        parts.append(f"{e.poste}")
                    if getattr(e, "organisation", None):
                        parts.append(f" — {e.organisation}")
                    if getattr(e, "type_experience", None):
                        parts.append(f" ({e.type_experience})")
                    doc.add_paragraph("".join(parts), style='List Bullet')
            else:
                doc.add_paragraph("Aucune expérience renseignée.")
            doc.add_paragraph(" ")

            doc.add_heading("Formations", level=2)
            forms_qs = u.formations.all()
            if forms_qs.exists():
                for f in forms_qs:
                    parts = []
                    if getattr(f, "formation", None):
                        parts.append(f.formation)
                    if getattr(f, "universite_institution", None):
                        parts.append(f" — {f.universite_institution}")
                    doc.add_paragraph("".join(parts), style='List Bullet')
            else:
                doc.add_paragraph("Aucune formation renseignée.")
            # Save doc to bytes and add to zip
            temp_bio = BytesIO()
            doc.save(temp_bio)
            temp_bio.seek(0)
            member_name = f"CV_{slugify(full_name or u.email)}.docx"
            zipf.writestr(member_name, temp_bio.getvalue())

            zip_bio.seek(0)
            response = HttpResponse(zip_bio.getvalue(), content_type="application/zip")
            response["Content-Disposition"] = 'attachment; filename="CVs_selection.zip"'
            return response


@login_required
def menu_view(request):

    return render(request, "cvtheque/menu.html")

# def contact_view(request):
#     return render(request,template_name="cvtheque/contact.html")

def formations_view(request):

    formations = cvtheque_models.Formation.objects.filter(candidat=request.user)
    form = forms.FormationForm()
    if request.method == 'POST':
        form = forms.FormationForm(request.POST,request.FILES)
        if form.is_valid():
            formation = form.save(commit=False)
            formation.candidat = request.user
            formation.save()

    context = {
        'form':form,
        'formations': formations,
    }

    return render(request,template_name="cvtheque/formations.html",context=context)

def remove_formation(request,formation_id):
    cvtheque_models.Formation.objects.filter(id = formation_id).delete()

    return redirect('formations')

@login_required
def edit_formation(request, formation_id):
    formation = get_object_or_404(cvtheque_models.Formation, id=formation_id, candidat=request.user)
    if request.method == 'POST':
        if 'edit_formation' in request.POST:
            form = forms.FormationForm(request.POST, instance=formation)
            if form.is_valid():
                form.save()
                return redirect('formations')
        elif 'delete_formation' in request.POST:
            form = forms.DeleteFormation(request.POST)
            if form.is_valid():
                formation.delete()
                return redirect('formations')
    else:
        form = forms.FormationForm(instance=formation)
        delete_form = forms.DeleteFormation()

    return render(request, 'cvtheque/edit_formations.html', {'edit_form': form, 'delete_form': delete_form})

def exp_professionnelles_view(request):
    exp_prof = cvtheque_models.ExperiencesProfessionnelles.objects.filter(candidat=request.user)
    form = forms.ExperiencesProfessionellesForm()
    if request.method == 'POST':
        form = forms.ExperiencesProfessionellesForm(request.POST, request.FILES)
        if form.is_valid():
            experience_professionnelle = form.save(commit=False)
            experience_professionnelle.candidat = request.user
            experience_professionnelle.save()

    context = {
        'form': form,
        'exp_prof':exp_prof
    }

    return render(request, template_name="cvtheque/exp_professionnelles.html",context=context)

def remove_exp_professionnelles(request,exp_prof_id):
    cvtheque_models.ExperiencesProfessionnelles.objects.filter(id = exp_prof_id).delete()
    return redirect('exp_professionnelles')
def competences_view(request):
    competences = cvtheque_models.Competence.objects.filter(candidat=request.user)
    form = forms.CompetenceForm()
    if request.method == 'POST':
        form = forms.CompetenceForm(request.POST)
        if form.is_valid():
            competence = form.save(commit=False)
            competence.candidat = request.user
            competence.save()

    context = {
        'form': form,
        'competences' : competences
    }
    return render(request, template_name="cvtheque/competences.html",context=context)


#Supprime une ou plusieurs competences
def remove_competence(request,competence_id):
    cvtheque_models.Competence.objects.filter(id=competence_id).delete()
    return redirect('competences')

def langues_view(request):
    langues = cvtheque_models.Langue.objects.filter(candidat=request.user)
    form = forms.LangueForm()
    if request.method == 'POST':
        form = forms.LangueForm(request.POST)
        if form.is_valid():
            langue = form.save(commit=False)
            langue.candidat = request.user
            langue.save()

    context = {
        'form': form,
        'langues' : langues
    }

    return render(request, template_name="cvtheque/langues.html",context=context)

def remove_langue(request,langue_id):
    cvtheque_models.Langue.objects.filter(id=langue_id).delete()
    return redirect('langues')



#@superuser_required
#def listes_cv_view(request):
    
    
#    candidats = authentication_models.User.objects.all()
#    return render(request, 'cvtheque/listes_des_cv.html', {'candidats': candidats})

@login_required
def listes_cv_view(request):
    # paramètres de filtre (ajoutez/renommez selon vos modèles)
    competence = request.GET.get('competence', '').strip()
    # removed competence_niveau: not present on Competence model
    type_competence = request.GET.get('type_competence', '').strip()
    type_experience = request.GET.get('type_experience', '').strip()
    organisation = request.GET.get('organisation', '').strip()
    poste = request.GET.get('poste', '').strip()
    formation = request.GET.get('formation', '').strip()
    formation_institution = request.GET.get('formation_institution', '').strip()
    langue = request.GET.get('langue', '').strip()
    langue_niveau = request.GET.get('langue_niveau', '').strip()
    search_query = request.GET.get('q', '').strip()

    candidats = authentication_models.User.objects.all()

    # filtres sur Competence (related_name='competences')
    if competence:
        candidats = candidats.filter(competences__competence__icontains=competence)
    if type_competence:
        candidats = candidats.filter(competences__type_competence__icontains=type_competence)

    # filtres sur Experiences (related_name='experiences')
    if type_experience:
        candidats = candidats.filter(experiences__type_experience__icontains=type_experience)
    if organisation:
        candidats = candidats.filter(experiences__organisation__icontains=organisation)
    if poste:
        candidats = candidats.filter(experiences__poste__icontains=poste)

    # filtres sur Formations (related_name='formations')
    # model fields: Formation.formation, Formation.universite_institution
    if formation:
        candidats = candidats.filter(formations__formation__icontains=formation)
    if formation_institution:
        candidats = candidats.filter(formations__universite_institution__icontains=formation_institution)

    # filtres sur Langues (related_name='langues')
    # model fields: Langue.langue_parlee, Langue.niveau_maitrise
    if langue:
        candidats = candidats.filter(langues__langue_parlee__icontains=langue)
    if langue_niveau:
        candidats = candidats.filter(langues__niveau_maitrise__icontains=langue_niveau)

    # recherche globale
    if search_query:
        candidats = candidats.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    candidats = candidats.prefetch_related('competences', 'experiences', 'formations', 'langues').distinct()

    # récupérations pour selects (optionnel)
    types_experience = cvtheque_models.ExperiencesProfessionnelles.objects.values_list('type_experience', flat=True).distinct()
    types_competence = cvtheque_models.Competence.objects.values_list('competence', flat=True).distinct()
    organisations = cvtheque_models.ExperiencesProfessionnelles.objects.values_list('organisation', flat=True).distinct()

    context = {
        'candidats': candidats,
        'types_experience': types_experience,
        'types_competence': types_competence,
        'organisations': organisations,
        'filters': request.GET,
    }
    return render(request, 'cvtheque/listes_des_cv.html', context)


def filter_instat(request):
    users = authentication_models.User.objects.filter(experiences__organisation__icontains='instat').distinct()
    data = [{'email': user.email, 'first_name': user.first_name, 'last_name': user.last_name} for user in users]
    return JsonResponse(data, safe=False)

def filter_enquetes(request):
    users = authentication_models.User.objects.filter(experiences__type_experience__icontains='enquete').distinct()
    data = [{'email': user.email,'first_name':user.first_name,'last_name':user.last_name} for user in users]
    return JsonResponse(data, safe=False)

def filter_recensements(request):
    users = authentication_models.User.objects.filter(experiences__type_experience__icontains='recensement').distinct()
    data = [{'email': user.email, 'first_name': user.first_name, 'last_name': user.last_name} for user in users]
    return JsonResponse(data, safe=False)

def filter_sondages(request):
    users = authentication_models.User.objects.filter(experiences__type_experience__icontains='sondage').distinct()
    data = [{'email': user.email,'first_name':user.first_name,'last_name':user.last_name} for user in users]
    return JsonResponse(data, safe=False)

def filter_points(request):
    users = authentication_models.User.objects.all().order_by('-points')
    data = [{'email': user.email, 'first_name': user.first_name, 'last_name': user.last_name} for user in users]
    return JsonResponse(data, safe=False)


def send_test_email(request):
    subject = 'Test Email'
    message = 'This is a test email from Django.'
    from_email = settings.EMAIL_HOST_USER
    recipient_list = ['chagaiboututo@gmail.com']  # Remplacez par votre adresse email

    send_mail(subject, message, from_email, recipient_list)
    return HttpResponse('Test email sent successfully.')