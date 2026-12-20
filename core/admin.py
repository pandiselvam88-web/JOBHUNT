from django.contrib import admin
from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):

    list_display = (
        'full_name',
        'user',
        'location',
        'experience',
        'company_name',
    )

    search_fields = ('full_name', 'user__username')