from django.db import models
from django.conf import settings


class Profile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    full_name = models.CharField(max_length=150)
    bio = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    skills = models.CharField(max_length=500, blank=True)

    experience = models.CharField(max_length=100, blank=True)

    education = models.CharField(max_length=200, blank=True)

    resume = models.FileField(
        upload_to='profile_resumes/',
        blank=True,
        null=True
    )

    linkedin = models.URLField(blank=True)
    portfolio = models.URLField(blank=True)

    company_name = models.CharField(max_length=200, blank=True)
    company_website = models.URLField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name