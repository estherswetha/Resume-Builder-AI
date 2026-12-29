from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import BuilderResume, CareerCertificate


# ============================================================
# CAREER VAULT DASHBOARD
# ============================================================

@login_required
def dashboard(request):
    query = request.GET.get("q", "").strip()

    resumes = BuilderResume.objects.filter(
        user=request.user
    ).order_by("-updated_at")

    if query:
        resumes = resumes.filter(
            Q(title__icontains=query)
            | Q(full_name__icontains=query)
            | Q(target_role__icontains=query)
            | Q(skills__icontains=query)
        )

    all_certificates = CareerCertificate.objects.filter(
        user=request.user
    ).order_by("-created_at")

    today = timezone.localdate()
    next_30_days = today + timedelta(days=30)

    expired_certificates = all_certificates.filter(
        expiry_date__lt=today
    )

    upcoming_certificates = all_certificates.filter(
        expiry_date__gte=today,
        expiry_date__lte=next_30_days
    )

    permanent_certificates = all_certificates.filter(
        expiry_date__isnull=True
    )

    context = {
        "resumes": resumes,
        "query": query,
        "total_resumes": resumes.count(),
        "certificates": all_certificates,
        "certificate_count": all_certificates.count(),
        "expired_certificates": expired_certificates,
        "upcoming_certificates": upcoming_certificates,
        "permanent_certificates": permanent_certificates,
    }

    return render(
        request,
        "resumes/career_vault/dashboard.html",
        context
    )


# ============================================================
# ADD OR EDIT CERTIFICATE
# ============================================================

@login_required
def certificate_form(request, pk=None):

    certificate = None

    if pk is not None:
        certificate = get_object_or_404(
            CareerCertificate,
            pk=pk,
            user=request.user
        )

    errors = []

    if request.method == "POST":

        name = request.POST.get(
            "certificate_name", ""
        ).strip()

        issuer = request.POST.get(
            "issuer", ""
        ).strip()

        credential_id = request.POST.get(
            "credential_id", ""
        ).strip()

        credential_url = request.POST.get(
            "credential_url", ""
        ).strip()

        issue_date_raw = request.POST.get(
            "issue_date", ""
        ).strip()

        expiry_date_raw = request.POST.get(
            "expiry_date", ""
        ).strip()

        notes = request.POST.get(
            "notes", ""
        ).strip()

        issue_date = None
        expiry_date = None

        if not name:
            errors.append("Enter a certificate name.")

        if not issuer:
            errors.append("Enter the issuing organization.")

        try:
            if issue_date_raw:
                issue_date = date.fromisoformat(issue_date_raw)
            if expiry_date_raw:
                expiry_date = date.fromisoformat(expiry_date_raw)
        except ValueError:
            errors.append("Enter valid certificate dates.")

        if (
            issue_date
            and expiry_date
            and expiry_date < issue_date
        ):
            errors.append(
                "Expiry date cannot be earlier than issue date."
            )

        if credential_url:
            try:
                URLValidator(
                    schemes=["http", "https"]
                )(credential_url)
            except ValidationError:
                errors.append(
                    "Enter a valid HTTPS or HTTP credential URL."
                )

        if not errors:

            if certificate is None:
                certificate = CareerCertificate(
                    user=request.user
                )

            certificate.certificate_name = name
            certificate.issuer = issuer
            certificate.credential_id = credential_id
            certificate.credential_url = credential_url
            certificate.issue_date = issue_date
            certificate.expiry_date = expiry_date
            certificate.notes = notes

            certificate.save()

            messages.success(
                request,
                "Certificate saved successfully!"
            )

            return redirect("resumes:career_vault_dashboard")

        messages.error(
            request,
            "Please correct the errors below."
        )

        data = request.POST

    else:
        data = {}

        if certificate:
            data = {
                "certificate_name": certificate.certificate_name,
                "issuer": certificate.issuer,
                "credential_id": certificate.credential_id,
                "credential_url": certificate.credential_url,
                "issue_date": certificate.issue_date,
                "expiry_date": certificate.expiry_date,
                "notes": certificate.notes,
            }

    return render(
        request,
        "resumes/career_vault/certificate_form.html",
        {
            "certificate": certificate,
            "data": data,
            "errors": errors,
        }
    )


# ============================================================
# DELETE CERTIFICATE
# ============================================================

@login_required
@require_POST
def delete_certificate(request, pk):

    certificate = get_object_or_404(
        CareerCertificate,
        pk=pk,
        user=request.user
    )

    certificate.delete()

    messages.success(
        request,
        "Certificate deleted successfully."
    )

    return redirect("resumes:career_vault_dashboard")


# ============================================================
# PROFILE LINKS MANAGER
# ============================================================

@login_required
def profile_links(request):

    resumes = BuilderResume.objects.filter(
        user=request.user
    ).order_by("-updated_at")

    if request.method == "POST":

        resume_id = request.POST.get("resume_id", "")

        resume = get_object_or_404(
            BuilderResume,
            pk=resume_id,
            user=request.user
        )

        links = {
            "linkedin": request.POST.get("linkedin", "").strip(),
            "github": request.POST.get("github", "").strip(),
            "portfolio": request.POST.get("portfolio", "").strip(),
        }

        validator = URLValidator(
            schemes=["http", "https"]
        )

        errors = []

        for field, value in links.items():
            if value:
                try:
                    validator(value)
                except ValidationError:
                    errors.append(
                        f"Enter a valid URL for {field.title()}."
                    )

        if not errors:
            resume.linkedin = links["linkedin"]
            resume.github = links["github"]
            resume.portfolio = links["portfolio"]

            resume.save(
                update_fields=[
                    "linkedin",
                    "github",
                    "portfolio",
                    "updated_at",
                ]
            )

            messages.success(
                request,
                "Your professional links have been updated."
            )

            return redirect("resumes:career_vault_dashboard")

        for error in errors:
            messages.error(request, error)

    return render(
        request,
        "resumes/career_vault/profile_links.html",
        {
            "resumes": resumes,
        }
    )


# ============================================================
# CAREER READINESS PASSPORT
# ============================================================

@login_required
def readiness_passport(request):

    resume = BuilderResume.objects.filter(
        user=request.user
    ).order_by("-updated_at").first()

    certificates = CareerCertificate.objects.filter(
        user=request.user
    )

    checks = []

    if resume:

        checks = [
            ("Full name", bool(resume.full_name)),
            ("Email address", bool(resume.email)),
            ("Phone number", bool(resume.phone)),
            ("Target job role", bool(resume.target_role)),
            ("Professional summary", bool(resume.professional_summary)),
            ("Education", bool(resume.education)),
            ("Work experience", bool(resume.experience)),
            ("Technical skills", bool(resume.skills)),
            ("Projects", bool(resume.projects)),
            ("LinkedIn profile", bool(resume.linkedin)),
            ("GitHub profile", bool(resume.github)),
            ("Portfolio", bool(resume.portfolio)),
            ("Certificates", certificates.exists()),
        ]

    completed = sum(
        1 for label, status in checks if status
    )

    total = len(checks)

    score = round(
        completed / total * 100
    ) if total else 0

    missing = [
        label
        for label, status in checks
        if not status
    ]

    return render(
        request,
        "resumes/career_vault/passport.html",
        {
            "resume": resume,
            "score": score,
            "completed": completed,
            "total": total,
            "checks": checks,
            "missing": missing,
            "certificate_count": certificates.count(),
            "generated_on": timezone.localdate(),
        }
    )