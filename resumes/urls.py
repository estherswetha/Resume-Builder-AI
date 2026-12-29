from django.urls import path

from . import views
from . import career_vault_views
from . import easy_resume_views

app_name = "resumes"


urlpatterns = [

    # =================================================
    # 1. EXISTING RESUME GENERATOR
    # =================================================

    path(
        "create/",
        views.create_resume,
        name="create_resume",
    ),

    path(
        "preview/<int:resume_id>/",
        views.resume_preview,
        name="resume_preview",
    ),

    path(
        "history/",
        views.resume_history,
        name="resume_history",
    ),


    # =================================================
    # 2. SMART RESUME BUILDER
    # =================================================

    path(
        "builder/",
        views.builder_create,
        name="builder_create",
    ),

    path(
        "builder/<int:pk>/edit/",
        views.builder_edit,
        name="builder_edit",
    ),

    path(
        "builder/<int:pk>/preview/",
        views.builder_preview,
        name="builder_preview",
    ),

    path(
        "builder/history/",
        views.builder_history,
        name="builder_history",
    ),

    path(
        "builder/<int:pk>/delete/",
        views.builder_delete,
        name="builder_delete",
    ),

    path(
        "builder/<int:pk>/ai-summary/",
        views.builder_ai_summary,
        name="builder_ai_summary",
    ),

    path(
        "builder/<int:pk>/ats-analysis/",
        views.builder_ats_analysis,
        name="builder_ats_analysis",
    ),

    path(
        "builder/<int:pk>/download/",
        views.builder_download,
        name="builder_download",
    ),


    # =================================================
    # 3. AI RESUME ARCHITECT
    # =================================================

    path(
        "architect/",
        views.feature_detail,
        {"feature_slug": "architect"},
        name="resume_architect",
    ),

    path(
        "architect/upload/",
        views.architect_upload,
        name="architect_upload",
    ),

    path(
        "architect/summaries/",
        views.architect_summary_hub,
        name="architect_summary_hub",
    ),

    path(
        "architect/summaries/generate/",
        views.architect_summaries,
        name="architect_summaries",
    ),

    path(
        "architect/project-enhancer/",
        views.architect_project_enhancer,
        name="architect_project_enhancer",
    ),

    path(
        "architect/templates/",
        views.architect_templates,
        name="architect_templates",
    ),

    path(
        "architect/library/",
        views.architect_library,
        name="architect_library",
    ),

    path(
        "architect/<int:pk>/preview/",
        views.architect_preview,
        name="architect_preview",
    ),

    path(
        "architect/<int:pk>/download/",
        views.architect_download,
        name="architect_download",
    ),


    # =================================================
    # 4. ATS INTELLIGENCE
    # =================================================

    path(
        "career-tools/ats/<slug:feature>/",
        views.ats_feature_action,
        name="ats_feature_action",
    ),

    path(
        "ats-intelligence/",
        views.feature_detail,
        {"feature_slug": "ats-intelligence"},
        name="ats_intelligence",
    ),


    # =================================================
    # 5. JOB MATCH AI
    # =================================================

    path(
        "career-tools/job-match/<slug:feature>/",
        views.job_match_feature_action,
        name="job_match_feature_action",
    ),

    path(
        "job-match/",
        views.feature_detail,
        {"feature_slug": "job-match"},
        name="job_match",
    ),


    # =================================================
    # 6. SMART SKILL ENHANCER
    # =================================================

    path(
        "career-tools/skill-enhancer/<slug:feature>/",
        views.skill_enhancer_feature_action,
        name="skill_enhancer_feature_action",
    ),

    path(
        "skill-enhancer/",
        views.feature_detail,
        {"feature_slug": "skill-enhancer"},
        name="skill_enhancer",
    ),


    # =================================================
    # 7. AI INTERVIEW COACH
    # =================================================

    path(
        "career-tools/interview-coach/<slug:feature>/",
        views.interview_coach_feature_action,
        name="interview_coach_feature_action",
    ),

    path(
        "interview-coach/",
        views.feature_detail,
        {"feature_slug": "interview-coach"},
        name="interview_coach",
    ),


    # =================================================
    # 8. CAREER VAULT DASHBOARD
    # =================================================

    path(
        "career-tools/career-vault/",
        career_vault_views.dashboard,
        name="career_vault_dashboard",
    ),

    path(
        "career-vault/",
        career_vault_views.dashboard,
        name="career_vault",
    ),


    # =================================================
    # 9. CAREER VAULT CERTIFICATE MANAGEMENT
    # =================================================

    path(
        "career-vault/certificates/add/",
        career_vault_views.certificate_form,
        name="career_certificate_add",
    ),

    path(
        "career-vault/certificates/<int:pk>/edit/",
        career_vault_views.certificate_form,
        name="career_certificate_edit",
    ),

    path(
        "career-vault/certificates/<int:pk>/delete/",
        career_vault_views.delete_certificate,
        name="career_certificate_delete",
    ),


    # =================================================
    # 10. CAREER VAULT PROFILE LINKS
    # =================================================

    path(
        "career-vault/profile-links/",
        career_vault_views.profile_links,
        name="career_profile_links",
    ),


    # =================================================
    # 11. CAREER READINESS PASSPORT
    # =================================================

    path(
        "career-vault/passport/",
        career_vault_views.readiness_passport,
        name="career_readiness_passport",
    ),


    # =================================================
    # 12. GENERIC CAREER FEATURE ROUTE
    # Keep this at the bottom.
    # =================================================

    path(
        "career-tools/<slug:feature_slug>/",
        views.feature_detail,
        name="career_tool_detail",
    ),
    path(
        "easy-start/",
        easy_resume_views.easy_start, 
        name="easy_start"
        ),
    path(
        "easy-start/quick-create/", 
        easy_resume_views.quick_create, 
        name="easy_quick_create"
        ),
    path(
        "easy-start/import/", 
        easy_resume_views.import_resume, 
        name="easy_import_resume"
        ),
    path(
        "easy-start/job-tailor/", 
        easy_resume_views.job_tailor, 
        name="easy_job_tailor"
        ),
    path(
    "easy-start/resume/<int:pk>/completion/",
    easy_resume_views.resume_completion,
    name="easy_resume_completion",
),

]