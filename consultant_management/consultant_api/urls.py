# ✅ Clean and working version of auth only (signup, login, logout, dashboard)
# ✅ No AI, no resume, no extra dashboard pages wired

# consultant_api/urls.py
from django.urls import path
from . import views
from django.urls import path
from django.contrib.auth.decorators import login_required
from .views import profile_view

urlpatterns = [
    path('', views.home_view, name='home'),

    # Consultant authentication
    path('consultant/signup/', views.consultant_signup, name='consultant_signup'),
    path('consultant/login/', views.consultant_login, name='consultant_login'),
    path('consultant/logout/', views.consultant_logout, name='consultant_logout'),
    path('consultant/dashboard/', views.consultant_dashboard_view, name='consultant_dashboard'),

    # Admin placeholders
    path('admin/login/', views.admin_login, name='admin_login'),
    path('admin/signup/', views.admin_signup, name='admin_signup'),
    path('admin/dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
     path('consultant/profile/', views.consultant_profile, name='consultant_profile'),
    
   
    
    path('consultant/notifications/', views.consultant_notifications, name='consultant_notifications'),
    path('consultant/tracker/', views.consultant_tracker, name='consultant_tracker'),

     path('consultant/reports/', views.attendance_report_view, name='consultant_reports'),
    path('consultant/settings/', views.consultant_settings, name='consultant_settings'),

    path('consultant/projects/', views.project_list_view, name='consultant_projects'),
    path('consultant/projects/add/', views.project_add_view, name='consultant_project_add'),
    path('consultant/resume/', views.resume_upload_view, name='consultant_resume'),
     path('consultant/dashboard/', views.consultant_dashboard_view, name='consultant_dashboard'),
     path('consultant/profile/', login_required(profile_view, login_url='consultant_login'), name='consultant_profile'),
    

    
# or for a list or upload page if different
# path('consultant/resume/upload/', views.resume_upload_view, name='consultant_resume_upload'),
# path('consultant/resume/list/', views.resume_list_view, name='consultant_resume_list'),


]
