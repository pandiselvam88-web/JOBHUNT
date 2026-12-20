from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.db.models import Q

from .models import Job
from applications.models import Application, SavedJob


# JOB LIST - ADVANCED SEARCH AND FILTER
def job_list(request):

    jobs = Job.objects.filter(is_active=True).order_by('-created_at')

    keyword = request.GET.get('keyword', '').strip()
    location = request.GET.get('location', '').strip()
    job_type = request.GET.get('job_type', '').strip()
    category = request.GET.get('category', '').strip()
    salary_min = request.GET.get('salary_min', '').strip()
    salary_max = request.GET.get('salary_max', '').strip()

    if keyword:
        jobs = jobs.filter(
            Q(title__icontains=keyword) |
            Q(company_name__icontains=keyword) |
            Q(skills__icontains=keyword) |
            Q(description__icontains=keyword)
        )

    if location:
        jobs = jobs.filter(location__icontains=location)

    valid_job_types = dict(Job.JOB_TYPE_CHOICES)
    valid_categories = dict(Job.CATEGORY_CHOICES)

    if job_type and job_type in valid_job_types:
        jobs = jobs.filter(job_type=job_type)

    if category and category in valid_categories:
        jobs = jobs.filter(category=category)

    if salary_min:
        try:
            jobs = jobs.filter(salary_max__gte=float(salary_min))
        except ValueError:
            salary_min = ''

    if salary_max:
        try:
            jobs = jobs.filter(salary_min__lte=float(salary_max))
        except ValueError:
            salary_max = ''

    saved_job_ids = []

    if request.user.is_authenticated and request.user.role == 'candidate':
        saved_job_ids = list(
            SavedJob.objects.filter(
                candidate=request.user
            ).values_list('job_id', flat=True)
        )

    return render(request, 'jobs/job_list.html', {
        'jobs': jobs,
        'saved_job_ids': saved_job_ids,
        'keyword': keyword,
        'location': location,
        'job_type': job_type,
        'category': category,
        'salary_min': salary_min,
        'salary_max': salary_max,
        'category_choices': Job.CATEGORY_CHOICES,
        'total_jobs': jobs.count(),
    })


# JOB DETAIL
def job_detail(request, job_id):

    job = get_object_or_404(Job, id=job_id, is_active=True)

    if request.method == 'POST':

        if not request.user.is_authenticated:
            login_url = reverse('login')
            return redirect(f'{login_url}?next=/jobs/{job.id}/')

        if request.user.role != 'candidate':
            messages.error(request, 'Only candidates can apply for jobs.')
            return redirect('job_detail', job_id=job.id)

        if Application.objects.filter(
            job=job,
            candidate=request.user
        ).exists():
            messages.warning(request, 'You have already applied for this job.')
            return redirect('job_detail', job_id=job.id)

        resume = request.FILES.get('resume')
        cover_letter = request.POST.get('cover_letter', '')

        if not resume:
            messages.error(request, 'Please upload your resume.')
            return redirect('job_detail', job_id=job.id)

        Application.objects.create(
            job=job,
            candidate=request.user,
            resume=resume,
            cover_letter=cover_letter
        )

        messages.success(request, 'Your application submitted successfully!')

        return redirect('job_detail', job_id=job.id)

    already_applied = False
    is_saved = False

    if request.user.is_authenticated and request.user.role == 'candidate':

        already_applied = Application.objects.filter(
            job=job,
            candidate=request.user
        ).exists()

        is_saved = SavedJob.objects.filter(
            job=job,
            candidate=request.user
        ).exists()

    return render(request, 'jobs/job_detail.html', {
        'job': job,
        'already_applied': already_applied,
        'is_saved': is_saved,
    })


# SAVE / UNSAVE JOB
@login_required
def save_job(request, job_id):

    if request.method != 'POST':
        return redirect('job_list')

    if request.user.role != 'candidate':
        messages.error(request, 'Only candidates can save jobs.')
        return redirect('job_list')

    job = get_object_or_404(Job, id=job_id, is_active=True)

    saved_job = SavedJob.objects.filter(
        candidate=request.user,
        job=job
    )

    if saved_job.exists():

        saved_job.delete()
        messages.success(request, 'Job removed from Saved Jobs!')

    else:

        SavedJob.objects.create(
            candidate=request.user,
            job=job
        )

        messages.success(request, 'Job saved successfully!')

    next_url = request.POST.get('next')

    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()}
    ):
        return redirect(next_url)

    return redirect('job_list')


# POST NEW JOB
@login_required
def post_job(request):

    if request.user.role != 'recruiter':
        messages.error(request, 'Only recruiters can post jobs.')
        return redirect('home')

    if request.method == 'POST':

        title = request.POST.get('title', '').strip()
        company_name = request.POST.get('company_name', '').strip()
        location = request.POST.get('location', '').strip()
        category = request.POST.get('category', 'other')
        job_type = request.POST.get('job_type', '')
        description = request.POST.get('description', '').strip()
        requirements = request.POST.get('requirements', '').strip()
        skills = request.POST.get('skills', '').strip()
        experience = request.POST.get('experience', '').strip()
        salary_min = request.POST.get('salary_min') or None
        salary_max = request.POST.get('salary_max') or None
        deadline = request.POST.get('deadline') or None

        valid_categories = dict(Job.CATEGORY_CHOICES)
        valid_job_types = dict(Job.JOB_TYPE_CHOICES)

        if not all([
            title, company_name, location, job_type,
            description, requirements, skills, experience
        ]):
            return render(request, 'jobs/post_job.html', {
                'error': 'Please fill all required fields.',
                'category_choices': Job.CATEGORY_CHOICES,
                'job_type_choices': Job.JOB_TYPE_CHOICES,
            })

        if category not in valid_categories or job_type not in valid_job_types:
            return render(request, 'jobs/post_job.html', {
                'error': 'Please select valid category and job type.',
                'category_choices': Job.CATEGORY_CHOICES,
                'job_type_choices': Job.JOB_TYPE_CHOICES,
            })

        try:

            if salary_min and salary_max and float(salary_min) > float(salary_max):
                raise ValueError

            Job.objects.create(
                recruiter=request.user,
                title=title,
                company_name=company_name,
                location=location,
                category=category,
                job_type=job_type,
                description=description,
                requirements=requirements,
                skills=skills,
                experience=experience,
                salary_min=salary_min,
                salary_max=salary_max,
                deadline=deadline
            )

        except (ValueError, TypeError):
            return render(request, 'jobs/post_job.html', {
                'error': 'Please enter valid salary and deadline details.',
                'category_choices': Job.CATEGORY_CHOICES,
                'job_type_choices': Job.JOB_TYPE_CHOICES,
            })

        messages.success(request, 'Your job has been posted successfully!')

        return redirect('recruiter_dashboard')

    return render(request, 'jobs/post_job.html', {
        'category_choices': Job.CATEGORY_CHOICES,
        'job_type_choices': Job.JOB_TYPE_CHOICES,
    })


# EDIT JOB
@login_required
def edit_job(request, job_id):

    if request.user.role != 'recruiter':
        messages.error(request, 'Only recruiters can edit jobs.')
        return redirect('home')

    job = get_object_or_404(
        Job,
        id=job_id,
        recruiter=request.user
    )

    if request.method == 'POST':

        title = request.POST.get('title', '').strip()
        company_name = request.POST.get('company_name', '').strip()
        location = request.POST.get('location', '').strip()
        category = request.POST.get('category', 'other')
        job_type = request.POST.get('job_type', '')
        description = request.POST.get('description', '').strip()
        requirements = request.POST.get('requirements', '').strip()
        skills = request.POST.get('skills', '').strip()
        experience = request.POST.get('experience', '').strip()
        salary_min = request.POST.get('salary_min') or None
        salary_max = request.POST.get('salary_max') or None
        deadline = request.POST.get('deadline') or None

        if not all([
            title, company_name, location, job_type,
            description, requirements, skills, experience
        ]):
            return render(request, 'jobs/edit_job.html', {
                'job': job,
                'error': 'Please fill all required fields.',
                'category_choices': Job.CATEGORY_CHOICES,
                'job_type_choices': Job.JOB_TYPE_CHOICES,
            })

        valid_categories = dict(Job.CATEGORY_CHOICES)
        valid_job_types = dict(Job.JOB_TYPE_CHOICES)

        if category not in valid_categories or job_type not in valid_job_types:
            return render(request, 'jobs/edit_job.html', {
                'job': job,
                'error': 'Please select valid category and job type.',
                'category_choices': Job.CATEGORY_CHOICES,
                'job_type_choices': Job.JOB_TYPE_CHOICES,
            })

        try:

            if salary_min and salary_max and float(salary_min) > float(salary_max):
                raise ValueError

            job.title = title
            job.company_name = company_name
            job.location = location
            job.category = category
            job.job_type = job_type
            job.description = description
            job.requirements = requirements
            job.skills = skills
            job.experience = experience
            job.salary_min = salary_min
            job.salary_max = salary_max
            job.deadline = deadline

            job.save()

        except (ValueError, TypeError):
            return render(request, 'jobs/edit_job.html', {
                'job': job,
                'error': 'Please enter valid salary and deadline details.',
                'category_choices': Job.CATEGORY_CHOICES,
                'job_type_choices': Job.JOB_TYPE_CHOICES,
            })

        messages.success(request, 'Job updated successfully!')

        return redirect('recruiter_dashboard')

    return render(request, 'jobs/edit_job.html', {
        'job': job,
        'category_choices': Job.CATEGORY_CHOICES,
        'job_type_choices': Job.JOB_TYPE_CHOICES,
    })


# DELETE JOB
@login_required
@require_POST
def delete_job(request, job_id):

    if request.user.role != 'recruiter':
        messages.error(request, 'Only recruiters can delete jobs.')
        return redirect('home')

    job = get_object_or_404(
        Job,
        id=job_id,
        recruiter=request.user
    )

    job.delete()

    messages.success(request, 'Job deleted successfully!')

    return redirect('recruiter_dashboard')


# ACTIVATE / DEACTIVATE JOB
@login_required
@require_POST
def toggle_job_status(request, job_id):

    if request.user.role != 'recruiter':
        messages.error(request, 'Only recruiters can change job status.')
        return redirect('home')

    job = get_object_or_404(
        Job,
        id=job_id,
        recruiter=request.user
    )

    job.is_active = not job.is_active
    job.save()

    if job.is_active:
        messages.success(request, 'Job activated successfully!')
    else:
        messages.success(request, 'Job deactivated successfully!')

    return redirect('recruiter_dashboard')