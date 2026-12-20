from django.urls import path
from . import views

urlpatterns = [
    path('', views.job_list, name='job_list'),

    # POST NEW JOB
    path('post-job/', views.post_job, name='post_job'),

    # EDIT JOB
    path('edit/<int:job_id>/', views.edit_job, name='edit_job'),

    # DELETE JOB
    path('delete/<int:job_id>/', views.delete_job, name='delete_job'),

    # ACTIVATE / DEACTIVATE JOB
    path('toggle-status/<int:job_id>/', views.toggle_job_status, name='toggle_job_status'),

    # JOB DETAIL
    path('<int:job_id>/', views.job_detail, name='job_detail'),

    # SAVE / UNSAVE JOB
    path('save/<int:job_id>/', views.save_job, name='save_job'),
]