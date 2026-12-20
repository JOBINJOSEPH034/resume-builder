from django.urls import path
from . import views, workspace, recovery, ai, google_auth, resume_check

urlpatterns = [
    path('resume-check/requirements/',resume_check.requirements),
    path('resume-check/',resume_check.reports),
    path('resume-check/<int:pk>/',resume_check.detail),
    path('auth/google/config/', google_auth.configuration),
    path('auth/google/challenge/', google_auth.challenge),
    path('auth/google/', google_auth.sign_in),
    path('workspace/assist/', ai.assist),
    path('workspace/linkedin/import/', ai.import_linkedin),
    path('auth/recovery/request/', recovery.request_code),
    path('auth/recovery/verify/', recovery.verify_code),
    path('auth/recovery/reset/', recovery.reset_password),
    path('workspace/config/', workspace.public_config),
    path('tutorials/', workspace.tutorials),
    path('resumes/', workspace.resumes),
    path('resumes/<int:pk>/', workspace.resume_detail),
    path('documents/', workspace.documents),
    path('documents/<int:pk>/', workspace.document_detail),
    path('workspace/generate/', workspace.generate),
    path('payments/orders/', workspace.payment_order),
    path('payments/verify/', workspace.payment_verify),
    path('payments/webhook/', workspace.payment_webhook),
    # Auth
    path('auth/register/', views.register, name='register'),
    path('auth/login/', views.login_view, name='login'),
    path('auth/logout/', views.logout_view, name='logout'),
    path('auth/me/', views.me, name='me'),
    path('auth/delete-account/', views.delete_account, name='delete_account'),

    # Downloads & ATS tracking
    path('track-download/', views.track_download, name='track_download'),
    path('track-ats/', views.track_ats, name='track_ats'),

    path('upgrade/', views.upgrade_plan, name='upgrade_plan'),

    # Offer / Free Tier
    path('offer/', views.get_active_offer, name='get_active_offer'),

    # AI Optimize
    path('optimize/', views.optimize_resume, name='optimize_resume'),

    # AI Parse Resume
    path('parse-resume/', views.parse_resume, name='parse_resume'),

    # Promo Code
    path('apply-promo/', views.apply_promo_code, name='apply_promo'),

    # One-time migration runner (secured by MIGRATE_SECRET env var — remove after use)
    path('migrate/', views.run_migrations, name='run_migrations'),
]
