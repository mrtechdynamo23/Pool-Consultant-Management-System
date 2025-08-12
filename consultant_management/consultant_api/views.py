import os
from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.conf import settings

from .models import Consultant, Project, ResumeUpload, AttendanceReport, JobRole
from .forms import ResumeUploadForm, AttendanceReportUploadForm, ProjectForm, ConsultantProfileUpdateForm
from .utils import extract_text_from_resume, parse_projects_nlp, calculate_skill_match_percentage, parse_teams_attendance_file
from .skill_extractor import extract_skills_from_text


# ------------------------- HOME VIEW -------------------------
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .forms import ConsultantProfileUpdateForm

@login_required(login_url='consultant_login')
def consultant_profile(request):
    consultant = request.user.consultant

    if request.method == 'POST':
        form = ConsultantProfileUpdateForm(request.POST, instance=consultant)
        if form.is_valid():
            form.save()
            return redirect('consultant_profile')
    else:
        form = ConsultantProfileUpdateForm(instance=consultant)

    context = {
        'consultant': consultant,
        'form': form
    }
    return render(request, 'frontend/consultant/profile.html', context)

def home_view(request):
    return render(request, 'frontend/home.html')


# ------------------------- CONSULTANT LOGIN -------------------------
def consultant_login(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, username=email, password=password)
        if user:
            login(request, user)
            return redirect('consultant_dashboard')
        else:
            return render(request, 'frontend/consultant/login.html', {'error': 'Invalid email or password'})
    return render(request, 'frontend/consultant/login.html')


# ------------------------- CONSULTANT LOGOUT -------------------------
def consultant_logout(request):
    logout(request)
    return redirect('consultant_login')


# ------------------------- CONSULTANT SIGNUP -------------------------
def consultant_signup(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        dob = request.POST.get('dob')
        address = request.POST.get('address')
        job_role_name = request.POST.get('jobrole')

        try:
            job_role_instance = JobRole.objects.get(name=job_role_name)
        except JobRole.DoesNotExist:
            job_role_instance = None

        # ✅ Create User
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=name
        )

        # ✅ Create Consultant
        Consultant.objects.create(
            user=user,
            dob=dob if dob else None,
            address=address if address else '',
            job_role=job_role_instance
        )

        return redirect('consultant_login')

    return render(request, 'frontend/consultant/signup.html')



# ------------------------- DASHBOARD VIEW -------------------------
@login_required(login_url='consultant_login')
def consultant_dashboard_view(request):
    try:
        consultant = request.user.consultant
    except Consultant.DoesNotExist:
        return HttpResponse("Consultant profile does not exist. Please sign up again or contact admin.")

    total_projects = Project.objects.filter(consultant=consultant).count()
    required_skills = consultant.job_role.skills.all() if consultant.job_role else []
    skill_match_percentage = getattr(consultant, 'skill_match_percentage', 0.0)
    matched_skills = getattr(consultant, 'matched_skills', [])
    missing_skills = getattr(consultant, 'missing_skills', [])

    context = {
        'consultant': consultant,
        'total_projects': total_projects,
        'skill_match_percentage': skill_match_percentage,
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
        'required_skills': required_skills,
    }
    return render(request, 'frontend/consultant/dashboard.html', context)


# ------------------------- RESUME UPLOAD VIEW -------------------------
@login_required(login_url='consultant_login')
@login_required(login_url='consultant_login')
def resume_upload_view(request):
    if request.method == 'POST':
        form = ResumeUploadForm(request.POST, request.FILES)
        if form.is_valid():
            # Save resume instance
            resume_instance = form.save(commit=False)
            resume_instance.user = request.user
            resume_instance.save()

            # Extract text from resume
            file_path = os.path.join(settings.MEDIA_ROOT, resume_instance.file.name)
            extracted_text = extract_text_from_resume(file_path)

            # Parse projects from text and save/update them
            parsed_projects = parse_projects_nlp(extracted_text)
            consultant = request.user.consultant

            max_length = Project._meta.get_field('name').max_length
            for proj in parsed_projects:
                name = proj['name'][:max_length]
                description = proj['description']
                Project.objects.update_or_create(
                    consultant=consultant,
                    name=name,
                    defaults={'description': description}
                )

            # Extract skills and calculate match percentage
            extracted_skills = extract_skills_from_text(extracted_text)
            job_role_skills = consultant.job_role.skills.all() if consultant.job_role else []

            skill_match_percentage, matched_skills, missing_skills = calculate_skill_match_percentage(
                extracted_skills, job_role_skills
            )

            # ✅ Convert sets to lists before saving to JSON
            consultant.skill_match_percentage = skill_match_percentage
            consultant.matched_skills = list(matched_skills)
            consultant.missing_skills = list(missing_skills)
            consultant.save()

            return redirect('consultant_dashboard')
    else:
        form = ResumeUploadForm()

    # Display uploaded resumes
    user_resumes = ResumeUpload.objects.filter(user=request.user).order_by('-uploaded_at')
    return render(request, 'frontend/consultant/resume_upload.html', {
        'form': form,
        'user_resumes': user_resumes
    })

# ------------------------- PROJECT MANAGEMENT -------------------------
@login_required(login_url='consultant_login')
def project_list_view(request):
    consultant = request.user.consultant
    projects = Project.objects.filter(consultant=consultant).order_by('-start_date')
    return render(request, 'frontend/consultant/projects.html', {'projects': projects})

@login_required(login_url='consultant_login')
def project_add_view(request):
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.consultant = request.user.consultant
            project.save()
            return redirect('consultant_projects')
    else:
        form = ProjectForm()
    return render(request, 'frontend/consultant/project_add.html', {'form': form})


# ------------------------- ATTENDANCE REPORT VIEW -------------------------
@login_required(login_url='consultant_login')
def attendance_report_view(request):
    consultant = request.user.consultant
    existing_report = AttendanceReport.objects.filter(consultant=consultant).order_by('-uploaded_at').first()

    if request.method == 'POST':
        form = AttendanceReportUploadForm(request.POST, request.FILES)
        if form.is_valid():
            file = form.cleaned_data['file']
            try:
                summary = parse_teams_attendance_file(file)
                AttendanceReport.objects.create(
                    consultant=consultant,
                    file=file,
                    summary_data=summary
                )
                messages.success(request, "Attendance report uploaded successfully.")
                return redirect('consultant_reports')
            except Exception as e:
                messages.error(request, f"Error: {str(e)}")
    else:
        form = AttendanceReportUploadForm()

    context = {
        'form': form,
        'report': existing_report,
        'summary': existing_report.summary_data if existing_report else None,
    }
    return render(request, 'frontend/consultant/attendance_report.html', context)


# ------------------------- CONSULTANT PROFILE UPDATE -------------------------
@login_required(login_url='consultant_login')
def profile_view(request):
    consultant = request.user.consultant
    if request.method == 'POST':
        form = ConsultantProfileUpdateForm(request.POST, instance=consultant)
        if form.is_valid():
            form.save()
            return redirect('consultant_profile')
    else:
        form = ConsultantProfileUpdateForm(instance=consultant)

    return render(request, 'frontend/consultant/profile.html', {
        'consultant': consultant,
        'form': form
    })


# ------------------------- OTHER UI PAGES -------------------------
@login_required
def consultant_notifications(request):
    return render(request, 'frontend/consultant/notifications.html')

@login_required
def consultant_tracker(request):
    return render(request, 'frontend/consultant/tracker.html')

@login_required
def consultant_reports(request):
    return render(request, 'frontend/consultant/reports.html')

@login_required
def consultant_settings(request):
    return render(request, 'frontend/consultant/settings.html')


# ------------------------- ADMIN PLACEHOLDERS -------------------------
def admin_login(request):
    return render(request, 'frontend/admin/login.html')

def admin_signup(request):
    return render(request, 'frontend/admin/signup.html')

def admin_dashboard_view(request):
    return render(request, 'frontend/admin/dashboard.html')
