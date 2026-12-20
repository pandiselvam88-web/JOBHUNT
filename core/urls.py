from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('login/', views.user_login, name='login'),
    path('register/', views.register, name='register'),
    path('logout/', views.user_logout, name='logout'),

    path('candidate-dashboard/', views.candidate_dashboard, name='candidate_dashboard'),
    path('recruiter-dashboard/', views.recruiter_dashboard, name='recruiter_dashboard'),

    path('recruiter-applications/', views.recruiter_applications, name='recruiter_applications'),

    path(
        'update-application-status/<int:application_id>/',
        views.update_application_status,
        name='update_application_status'
    ),

    path('my-applications/', views.my_applications, name='my_applications'),
    path('my-profile/', views.my_profile, name='my_profile'),
    path('my-resume/', views.my_resume, name='my_resume'),
    path('saved-jobs/', views.saved_jobs, name='saved_jobs'),

    path('settings/', views.user_settings, name='user_settings'),
]