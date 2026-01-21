"""
URL configuration for instat_cv_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

from cvtheque import views

from accounts import views as account_views
from django.contrib.auth.views import LoginView, PasswordChangeView, PasswordChangeDoneView

app_name = 'cvtheque'

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", account_views.home, name="home"),
    

    path('listes_cv/', views.listes_cv_view, name='listes-cv'),
    path('filter/points/', views.filter_points, name='filter_point'),
    path('filter/instat/', views.filter_instat, name='filter_instat'),
    path('filter/enquetes/', views.filter_enquetes, name='filter-enquete'),
    path('filter/recensements/', views.filter_recensements, name='filter-recensement'),
    path('filter/sondages/', views.filter_sondages, name='filter_sondages'),

    path('menu/', views.menu_view, name='menu'),
    path('formations/', views.formations_view, name='formations'),
    path('formations/<int:formation_id>/', views.remove_formation, name='remove-formation'),
    path('exp_professionnelles/', views.exp_professionnelles_view, name='exp_professionnelles'),
    path('exp_professionnelles/<int:exp_prof_id>/', views.remove_exp_professionnelles, name='remove-exp-prof'),
    path('competences/', views.competences_view, name='competences'),
    path('competences/<int:competence_id>/', views.remove_competence, name='remove-competence'),
    path('langues/', views.langues_view, name='langues'),
    path('langues/<int:langue_id>/', views.remove_langue, name='remove-langue'),

    path('cv/download/<int:candidat_id>/', views.download_cv, name='download_cv'),
    path('cv/download_selected/', views.download_selected_cvs, name='download_selected_cvs'),
    path('register/', account_views.register_view, name='register'),
    path('verify-email/<int:user_id>/', account_views.verify_email_view, name='verify_email'),
    path('resend-verification/', account_views.resend_verification, name='resend_verification'),
    path('login/', account_views.login_view, name='login'),
    path('logout/', account_views.logout_view, name='logout'),
    path('forgot-password/', account_views.forgot_password_view, name='forgot_password'),
    path('reset-password/<int:user_id>/', account_views.reset_password_view, name='reset_password'),

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
