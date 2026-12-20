from applications.models import Application, SavedJob
from jobs.models import Job
from .models import Profile

import re

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.core.files.images import get_image_dimensions

User = get_user_model()


# HOME PAGE
def home(request):

    featured_jobs = Job.objects.filter(
        is_active=True
    ).order_by('-created_at')[:3]

    return render(request, 'home.html', {
        'featured_jobs': featured_jobs
    })


# USER LOGIN
def user_login(request):

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        next_url = request.POST.get('next')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            auth_login(request, user)

            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()}
            ):
                return redirect(next_url)

            if user.role == 'candidate':
                return redirect('candidate_dashboard')

            elif user.role == 'recruiter':
                return redirect('recruiter_dashboard')

            return redirect('home')

        return render(request, 'login.html', {
            'error': 'Invalid username or password!'
        })

    return render(request, 'login.html')


# USER REGISTRATION
def register(request):

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        role = request.POST.get('role', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        errors = []

        # REQUIRED FIELD VALIDATION
        if not username:
            errors.append('Username is required.')

        if not email:
            errors.append('Email is required.')

        if not password:
            errors.append('Password is required.')

        if not confirm_password:
            errors.append('Please confirm your password.')

        if not role:
            errors.append('Please select an account type.')

        # USERNAME VALIDATION
        if username and User.objects.filter(
            username__iexact=username
        ).exists():
            errors.append('Username already exists.')

        # EMAIL VALIDATION
        if email:

            try:
                validate_email(email)
            except ValidationError:
                errors.append('Please enter a valid email address.')

            if User.objects.filter(
                email__iexact=email
            ).exists():
                errors.append('Email address already registered.')

        # PHONE VALIDATION
        if phone and not re.fullmatch(r'[0-9]{10}', phone):
            errors.append('Phone number must contain exactly 10 digits.')

        # ROLE VALIDATION
        if role and role not in ['candidate', 'recruiter']:
            errors.append('Invalid account type.')

        # PASSWORD MATCH VALIDATION
        if password and confirm_password and password != confirm_password:
            errors.append('Passwords do not match.')

        # PASSWORD STRENGTH VALIDATION
        if password and username and email:

            temporary_user = User(
                username=username,
                email=email
            )

            try:
                validate_password(password, user=temporary_user)
            except ValidationError as error:
                errors.extend(error.messages)

        elif password:

            try:
                validate_password(password)
            except ValidationError as error:
                errors.extend(error.messages)

        # DISPLAY ERRORS
        if errors:

            return render(request, 'register.html', {
                'error': ' '.join(errors)
            })

        # CREATE USER
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        user.phone = phone
        user.role = role
        user.save()

        messages.success(
            request,
            'Registration successful! Please login.'
        )

        return redirect('login')

    return render(request, 'register.html')


# CANDIDATE DASHBOARD
@login_required
def candidate_dashboard(request):

    if request.user.role != 'candidate':
        return redirect('home')

    total_applications = Application.objects.filter(
        candidate=request.user
    ).count()

    shortlisted_applications = Application.objects.filter(
        candidate=request.user,
        status='shortlisted'
    ).count()

    total_saved_jobs = SavedJob.objects.filter(
        candidate=request.user
    ).count()

    recommended_jobs = Job.objects.filter(
        is_active=True
    ).order_by('-created_at')[:6]

    profile, created = Profile.objects.get_or_create(
        user=request.user,
        defaults={
            'full_name': request.user.username
        }
    )

    profile_fields = [
        profile.full_name,
        request.user.email,
        request.user.phone,
        profile.bio,
        profile.location,
        profile.skills,
        profile.experience,
        profile.education,
        profile.linkedin,
        profile.portfolio,
        profile.resume,
        request.user.profile_image,
    ]

    total_profile_fields = len(profile_fields)

    completed_profile_fields = sum(
        1 for field in profile_fields if field
    )

    profile_percentage = round(
        (completed_profile_fields / total_profile_fields) * 100
    )

    return render(request, 'candidate_dashboard.html', {
        'total_applications': total_applications,
        'shortlisted_applications': shortlisted_applications,
        'total_saved_jobs': total_saved_jobs,
        'recommended_jobs': recommended_jobs,
        'profile_percentage': profile_percentage,
        'completed_profile_fields': completed_profile_fields,
        'total_profile_fields': total_profile_fields,
    })


# RECRUITER DASHBOARD
@login_required
def recruiter_dashboard(request):

    if request.user.role != 'recruiter':
        return redirect('home')

    jobs = Job.objects.filter(
        recruiter=request.user
    ).order_by('-created_at')

    total_jobs = jobs.count()

    active_jobs = jobs.filter(
        is_active=True
    ).count()

    inactive_jobs = jobs.filter(
        is_active=False
    ).count()

    total_applications = Application.objects.filter(
        job__recruiter=request.user
    ).count()

    return render(request, 'recruiter_dashboard.html', {
        'jobs': jobs,
        'total_jobs': total_jobs,
        'active_jobs': active_jobs,
        'inactive_jobs': inactive_jobs,
        'total_applications': total_applications,
    })


# RECRUITER APPLICATIONS
@login_required
def recruiter_applications(request):

    if request.user.role != 'recruiter':
        return redirect('home')

    applications = Application.objects.filter(
        job__recruiter=request.user
    ).select_related(
        'job',
        'candidate'
    ).order_by('-applied_at')

    return render(request, 'recruiter_applications.html', {
        'applications': applications
    })


# UPDATE APPLICATION STATUS
@login_required
@require_POST
def update_application_status(request, application_id):

    if request.user.role != 'recruiter':
        return redirect('home')

    application = get_object_or_404(
        Application,
        id=application_id,
        job__recruiter=request.user
    )

    new_status = request.POST.get('status')

    valid_statuses = dict(Application.STATUS_CHOICES)

    if new_status not in valid_statuses:
        messages.error(request, 'Invalid application status!')
        return redirect('recruiter_applications')

    application.status = new_status
    application.save()

    messages.success(
        request,
        f"Application status updated to {valid_statuses[new_status]}!"
    )

    return redirect('recruiter_applications')


# USER LOGOUT
def user_logout(request):

    logout(request)

    return redirect('login')


# MY APPLICATIONS
@login_required
def my_applications(request):

    applications = Application.objects.filter(
        candidate=request.user
    ).select_related('job').order_by('-applied_at')

    return render(request, 'my_applications.html', {
        'applications': applications
    })


# MY PROFILE
@login_required
def my_profile(request):

    profile, created = Profile.objects.get_or_create(
        user=request.user,
        defaults={
            'full_name': request.user.username
        }
    )

    if request.method == 'POST':

        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        bio = request.POST.get('bio', '').strip()
        location = request.POST.get('location', '').strip()
        skills = request.POST.get('skills', '').strip()
        experience = request.POST.get('experience', '').strip()
        education = request.POST.get('education', '').strip()
        linkedin = request.POST.get('linkedin', '').strip()
        portfolio = request.POST.get('portfolio', '').strip()

        errors = []

        required_fields = {
            'Full name': full_name,
            'Email': email,
            'Phone': phone,
            'Professional bio': bio,
            'Location': location,
            'Skills': skills,
            'Experience': experience,
            'Education': education,
            'LinkedIn URL': linkedin,
            'Portfolio URL': portfolio,
        }

        for field_name, value in required_fields.items():

            if not value:
                errors.append(f'{field_name} is required.')

        # EMAIL VALIDATION
        if email:

            try:
                validate_email(email)
            except ValidationError:
                errors.append('Please enter a valid email address.')

            if User.objects.filter(
                email__iexact=email
            ).exclude(pk=request.user.pk).exists():
                errors.append('This email address is already registered.')

        # PHONE VALIDATION
        if phone and not re.fullmatch(r'[0-9]{10}', phone):
            errors.append('Phone number must contain exactly 10 digits.')

        # URL VALIDATION
        for field_name, value in [
            ('LinkedIn', linkedin),
            ('Portfolio', portfolio)
        ]:

            if value and not re.match(
                r'^https?://.+\..+',
                value,
                re.IGNORECASE
            ):
                errors.append(
                    f'Please enter a valid {field_name} URL starting with http:// or https://.'
                )

        # RESUME VALIDATION
        resume_file = request.FILES.get('resume')

        if not profile.resume and not resume_file:
            errors.append('Please upload your resume.')

        if resume_file:

            if not resume_file.name.lower().endswith('.pdf'):
                errors.append('Resume must be a PDF file.')

            elif resume_file.content_type not in [
                'application/pdf',
                'application/x-pdf'
            ]:
                errors.append('Invalid resume file type.')

        # PROFILE IMAGE VALIDATION
        image_file = request.FILES.get('profile_image')

        if not request.user.profile_image and not image_file:
            errors.append('Please upload your profile image.')

        if image_file:

            if not image_file.content_type or not image_file.content_type.startswith('image/'):
                errors.append('Please upload a valid image file.')

            else:

                try:
                    dimensions = get_image_dimensions(image_file)

                    if not dimensions:
                        errors.append('Uploaded profile image is invalid.')

                except Exception:
                    errors.append('Uploaded profile image is invalid.')

                image_file.seek(0)

        if errors:

            return render(request, 'my_profile.html', {
                'profile': profile,
                'errors': errors,
                'form_data': request.POST,
            })

        # SAVE PROFILE DETAILS
        profile.full_name = full_name
        profile.bio = bio
        profile.location = location
        profile.skills = skills
        profile.experience = experience
        profile.education = education
        profile.linkedin = linkedin
        profile.portfolio = portfolio

        if resume_file:
            profile.resume = resume_file

        profile.save()

        # SAVE USER DETAILS
        request.user.email = email
        request.user.phone = phone

        if image_file:
            request.user.profile_image = image_file

        request.user.save()

        return render(request, 'my_profile.html', {
            'profile': profile,
            'success': 'Profile updated successfully!'
        })

    return render(request, 'my_profile.html', {
        'profile': profile
    })


# MY RESUME
@login_required
def my_resume(request):

    try:
        profile = request.user.profile
    except Profile.DoesNotExist:
        return redirect('my_profile')

    if profile.resume:
        return redirect(profile.resume.url)

    return redirect('my_profile')


# SAVED JOBS
@login_required
def saved_jobs(request):

    if request.user.role != 'candidate':
        return redirect('home')

    saved_jobs = SavedJob.objects.filter(
        candidate=request.user
    ).select_related('job').order_by('-saved_at')

    return render(request, 'saved_jobs.html', {
        'saved_jobs': saved_jobs
    })


# USER SETTINGS
@login_required
def user_settings(request):

    password_form = PasswordChangeForm(request.user)

    if request.method == 'POST':

        password_form = PasswordChangeForm(
            request.user,
            request.POST
        )

        if password_form.is_valid():

            user = password_form.save()

            update_session_auth_hash(request, user)

            messages.success(
                request,
                'Your password has been changed successfully!'
            )

            return redirect('user_settings')

        messages.error(
            request,
            'Please correct the errors below.'
        )

    return render(request, 'settings.html', {
        'password_form': password_form
    })