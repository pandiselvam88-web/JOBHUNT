from django.contrib import admin
from .models import Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'company_name',
        'location',
        'job_type',
        'recruiter',
        'is_active',
        'created_at',
    )

    list_filter = ('job_type', 'is_active', 'location')

    search_fields = ('title', 'company_name', 'location')

    list_editable = ('is_active',)