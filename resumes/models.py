from django.core.validators import FileExtensionValidator

from django.conf import settings
from django.db import models


# ============================================================
# 1. EXISTING RESUME MODEL
# ============================================================

class Resume(models.Model):

    JOB_ROLES = [
        ("Python Developer", "Python Developer"),
        ("Data Analyst", "Data Analyst"),
        ("Web Developer", "Web Developer"),
        ("Java Developer", "Java Developer"),
        ("Full Stack Developer", "Full Stack Developer"),
        ("AI Engineer", "AI Engineer"),
        ("Other", "Other"),
    ]

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="generated_resumes"
    )

    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    location = models.CharField(max_length=200, blank=True)

    target_role = models.CharField(
        max_length=100,
        choices=JOB_ROLES
    )

    education = models.TextField()
    skills = models.TextField()
    experience = models.TextField(blank=True)
    projects = models.TextField()
    certifications = models.TextField(blank=True)
    professional_summary = models.TextField(blank=True)
    generated_content = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} - {self.target_role}"


# ============================================================
# 2. EXISTING SMART RESUME BUILDER MODEL
# ============================================================

class BuilderResume(models.Model):

    CAREER_LEVELS = [
        ("student", "Student"),
        ("fresher", "Fresher"),
        ("experienced", "Experienced Professional"),
    ]

    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("completed", "Completed"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="builder_resumes"
    )

    title = models.CharField(
        max_length=200,
        default="My Professional Resume"
    )

    career_level = models.CharField(
        max_length=20,
        choices=CAREER_LEVELS,
        default="fresher"
    )

    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    location = models.CharField(max_length=200, blank=True)

    linkedin = models.URLField(blank=True)
    portfolio = models.URLField(blank=True)
    github = models.URLField(blank=True)

    target_role = models.CharField(max_length=150, blank=True)
    professional_summary = models.TextField(blank=True)

    education = models.TextField(
        blank=True,
        help_text="Enter each qualification on a separate line."
    )

    experience = models.TextField(
        blank=True,
        help_text="Enter your work experience or internships."
    )

    skills = models.TextField(
        blank=True,
        help_text="Separate skills with commas."
    )

    projects = models.TextField(
        blank=True,
        help_text="Enter your projects and descriptions."
    )

    certifications = models.TextField(blank=True)
    job_description = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft"
    )

    ats_score = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.title} - {self.full_name}"


# ============================================================
# 3. AI INTERVIEW COACH - INTERVIEW HISTORY MODEL
# ============================================================

class InterviewPractice(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="interview_practices"
    )

    resume = models.ForeignKey(
        "BuilderResume",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="interview_practices"
    )

    category = models.CharField(
        max_length=40
    )

    question = models.TextField()

    answer = models.TextField()

    score = models.PositiveSmallIntegerField(
        default=0
    )

    feedback = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.user} - {self.category} "
            f"- {self.created_at:%Y-%m-%d}"
        )


class CareerCertificate(models.Model):
    """A private certificate or credential saved by one account."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="career_certificates",
    )
    title = models.CharField(max_length=180)
    issuer = models.CharField(max_length=180)
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    credential_url = models.URLField(blank=True)
    skills = models.CharField(max_length=500, blank=True)
    attachment = models.FileField(
        upload_to="career_certificates/%Y/%m/",
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["pdf", "png", "jpg", "jpeg"])],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} - {self.issuer}"

