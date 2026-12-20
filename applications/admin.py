from django.contrib import admin
from .models import Application, SavedJob


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):

    list_display = (
        'candidate',
        'job',
        'status',
        'applied_at',
    )

    list_filter = ('status', 'applied_at')

    search_fields = (
        'candidate__username',
        'job__title',
    )

    list_editable = ('status',)


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):

    list_display = (
        'candidate',
        'job',
        'saved_at',
    )

    list_filter = ('saved_at',)

    search_fields = (
        'candidate__username',
        'job__title',
    )