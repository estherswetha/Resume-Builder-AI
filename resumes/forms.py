
from django import forms
from .models import Resume, BuilderResume


# ============================================================
# 1. EXISTING RESUME GENERATOR FORM
# ============================================================

class ResumeForm(forms.ModelForm):

    class Meta:
        model = Resume

        fields = [
            "full_name",
            "email",
            "phone",
            "location",
            "target_role",
            "education",
            "skills",
            "experience",
            "projects",
            "certifications",
            "professional_summary",
        ]

        widgets = {
            "full_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your full name",
            }),

            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your email",
            }),

            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your phone number",
            }),

            "location": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your location",
            }),

            "target_role": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your target job role",
            }),

            "education": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Enter your education details",
            }),

            "skills": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Enter your technical and soft skills",
            }),

            "experience": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Enter your work experience",
            }),

            "projects": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Describe your projects",
            }),

            "certifications": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Enter your certifications",
            }),

            "professional_summary": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Enter your professional summary",
            }),
        }


# ============================================================
# 2. SMART RESUME BUILDER FORM
# ============================================================

class BuilderResumeForm(forms.ModelForm):

    class Meta:
        model = BuilderResume

        fields = [
            "title",
            "career_level",
            "full_name",
            "email",
            "phone",
            "location",
            "linkedin",
            "portfolio",
            "github",
            "target_role",
            "professional_summary",
            "education",
            "experience",
            "skills",
            "projects",
            "certifications",
            "job_description",
        ]

        widgets = {
            "title": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Example: Python Developer Resume",
            }),

            "career_level": forms.Select(attrs={
                "class": "form-control",
            }),

            "full_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your full name",
            }),

            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your email address",
            }),

            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your phone number",
            }),

            "location": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "City, Country",
            }),

            "linkedin": forms.URLInput(attrs={
                "class": "form-control",
                "placeholder": "https://linkedin.com/in/your-profile",
            }),

            "portfolio": forms.URLInput(attrs={
                "class": "form-control",
                "placeholder": "https://your-portfolio.com",
            }),

            "github": forms.URLInput(attrs={
                "class": "form-control",
                "placeholder": "https://github.com/your-username",
            }),

            "target_role": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Example: Python Developer",
            }),

            "professional_summary": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Write your professional summary",
            }),

            "education": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Enter your education details",
            }),

            "experience": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Enter your work experience",
            }),

            "skills": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Python, SQL, Django, HTML, CSS...",
            }),

            "projects": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Describe your projects and contributions",
            }),

            "certifications": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Enter your certifications",
            }),

            "job_description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Paste the target job description for ATS analysis",
            }),
        }
