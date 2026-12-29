"""Easy Resume tools for ResumeGen.AI.

Uses the existing BuilderResume model and BuilderResumeForm. No database
migration is required. All imported content is saved as a draft for review.
"""

import re
from collections import Counter
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import BuilderResumeForm
from .models import BuilderResume


MAX_UPLOAD_BYTES = 8 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def _text(value):
    return (value or "").strip()


def _career_readiness(resume):
    """Return factual completeness checks for a saved BuilderResume."""
    checks = [
        ("Full name", bool(_text(resume.full_name)), "Add your full name."),
        ("Email address", bool(_text(resume.email)), "Add a working email address."),
        ("Phone number", bool(_text(resume.phone)), "Add a contact number."),
        ("Target role", bool(_text(resume.target_role)), "Choose the role you are targeting."),
        ("Professional summary", bool(_text(resume.professional_summary)), "Write a short profile summary."),
        ("Education", bool(_text(resume.education)), "Add your degree, institution and dates."),
        ("Skills", bool(_text(resume.skills)), "List skills you can demonstrate."),
        ("Projects", bool(_text(resume.projects)), "Add at least one project and your contribution."),
        ("Experience", bool(_text(resume.experience)), "Add experience, internship or relevant volunteering; use 'No formal experience yet' if appropriate."),
        ("LinkedIn", bool(_text(resume.linkedin)), "Add your LinkedIn URL if you have one."),
        ("GitHub", bool(_text(resume.github)), "Add your GitHub URL if relevant."),
        ("Portfolio", bool(_text(resume.portfolio)), "Add your portfolio URL if available."),
        ("Certifications", bool(_text(resume.certifications)), "Add relevant certifications or state 'None'."),
    ]
    completed = sum(1 for _, done, _ in checks if done)
    total = len(checks)
    score = round(completed * 100 / total) if total else 0
    missing = [(label, tip) for label, done, tip in checks if not done]
    return {"checks": checks, "completed": completed, "total": total, "score": score, "missing": missing}


def _suggest_summary(data):
    """Create a conservative local summary using only submitted facts.

    This is a starter suggestion, not a claim that an AI model was called.
    The user can edit it before saving the resume.
    """
    name = _text(data.get("full_name"))
    role = _text(data.get("target_role")) or "a suitable professional role"
    skills = _text(data.get("skills"))
    education = _text(data.get("education"))
    projects = _text(data.get("projects"))
    experience = _text(data.get("experience"))

    parts = []
    opener = "Career-focused candidate"
    if name:
        opener = f"{name} is a career-focused candidate"
    parts.append(f"{opener} targeting {role}.")
    if skills:
        parts.append(f"Skills include {skills[:350]}.")
    if education:
        parts.append(f"Education: {education[:250]}.")
    if projects:
        parts.append(f"Project experience includes {projects[:300]}.")
    elif experience:
        parts.append(f"Relevant experience includes {experience[:300]}.")
    return " ".join(parts)


def _split_sections(text):
    """Lightweight section parser for ordinary, text-based PDF/DOCX resumes."""
    headings = {
        "summary": {"summary", "profile", "professional summary", "objective", "career objective", "about me"},
        "education": {"education", "academic background", "qualifications", "academic qualifications"},
        "experience": {"experience", "work experience", "employment", "employment history", "internship", "internships"},
        "skills": {"skills", "technical skills", "core skills", "competencies", "technologies"},
        "projects": {"projects", "academic projects", "personal projects", "project experience"},
        "certifications": {"certifications", "certificates", "licenses", "courses"},
    }
    lookup = {re.sub(r"[^a-z ]", "", h.lower()).strip(): key for key, values in headings.items() for h in values}
    sections = {key: [] for key in headings}
    current = None
    intro = []
    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip(" \t•*-|")
        if not line:
            continue
        normalized = re.sub(r"[^a-z ]", "", line.lower()).strip()
        # Section headings are normally short; do not classify long sentences.
        section = lookup.get(normalized) if len(line) < 45 else None
        if section:
            current = section
            continue
        if current:
            sections[current].append(line)
        else:
            intro.append(line)
    return {key: "\n".join(value).strip() for key, value in sections.items()}, intro


def _extract_resume_text(uploaded):
    """Extract text from PDF/DOCX. Scanned image-only PDFs need OCR and are rejected."""
    filename = uploaded.name or "resume"
    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Please upload a PDF or DOCX file.")
    if uploaded.size > MAX_UPLOAD_BYTES:
        raise ValueError("The file is larger than 8 MB. Please upload a smaller file.")

    file_bytes = uploaded.read()
    if not file_bytes:
        raise ValueError("The uploaded file is empty.")

    if extension == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("PDF import needs pypdf. Install it with: python -m pip install pypdf") from exc
        try:
            reader = PdfReader(BytesIO(file_bytes))
            extracted = "\n".join((page.extract_text() or "") for page in reader.pages[:30])
        except Exception as exc:
            raise ValueError("This PDF could not be read. Try opening it and saving it again as a PDF.") from exc
    else:
        try:
            from docx import Document
        except ImportError as exc:
            raise RuntimeError("DOCX import needs python-docx. Install it with: python -m pip install python-docx") from exc
        try:
            document = Document(BytesIO(file_bytes))
            pieces = [p.text for p in document.paragraphs if p.text.strip()]
            for table in document.tables:
                for row in table.rows:
                    pieces.append(" | ".join(cell.text for cell in row.cells))
            extracted = "\n".join(pieces)
        except Exception as exc:
            raise ValueError("This DOCX file could not be read. Please re-save it in Microsoft Word and retry.") from exc

    extracted = extracted.strip()
    if len(extracted) < 40:
        raise ValueError("Very little text was found. This may be a scanned/image-only PDF. Please use a text-based PDF or DOCX.")
    return extracted[:30000]


def _prefill_from_resume_text(extracted):
    sections, intro = _split_sections(extracted)
    all_lines = [line.strip() for line in extracted.splitlines() if line.strip()]

    email_match = re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", extracted, re.I)
    phone_match = re.search(r"(?:\+?\d[\d\s().-]{7,}\d)", extracted)
    linkedin_match = re.search(r"https?://(?:www\.)?linkedin\.com/[^\s)]+", extracted, re.I)
    github_match = re.search(r"https?://(?:www\.)?github\.com/[^\s)]+", extracted, re.I)
    portfolio_match = re.search(r"https?://[^\s)]+", extracted, re.I)

    # Candidate names are not always the first line. This conservative guess is editable.
    candidate_name = ""
    for line in all_lines[:8]:
        clean = re.sub(r"[^A-Za-z .'-]", "", line).strip()
        words = clean.split()
        headings_to_skip = {"professional summary", "summary", "profile", "education", "experience", "work experience", "technical skills", "skills", "projects", "certifications", "contact", "objective", "career objective"}
        if 2 <= len(words) <= 4 and len(clean) >= 5 and clean.lower() not in headings_to_skip and "@" not in line and not re.search(r"resume|curriculum|linkedin|github", line, re.I):
            candidate_name = clean[:150]
            break

    # Use the model's first declared career-level choice, if available.
    career_field = BuilderResume._meta.get_field("career_level")
    career_level = career_field.get_default()
    if not career_level and career_field.choices:
        career_level = career_field.choices[0][0]

    education = sections["education"]
    experience = sections["experience"]
    skills = sections["skills"]
    projects = sections["projects"]
    certifications = sections["certifications"]
    summary = sections["summary"]
    if not summary and intro:
        # Avoid placing a candidate name/contact details in the summary field.
        summary = "\n".join(line for line in intro if "@" not in line and not re.search(r"linkedin|github|\+?\d[\d\s().-]{7,}", line, re.I))[:1200]

    data = {
        "title": f"{candidate_name or 'Imported'} - Resume"[:150],
        "career_level": career_level,
        "full_name": candidate_name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0).strip()[:30] if phone_match else "",
        "linkedin": linkedin_match.group(0).rstrip(".,;)") if linkedin_match else "",
        "github": github_match.group(0).rstrip(".,;)") if github_match else "",
        "portfolio": portfolio_match.group(0).rstrip(".,;)") if portfolio_match and not (linkedin_match and portfolio_match.group(0) == linkedin_match.group(0)) else "",
        "professional_summary": summary[:3000],
        "education": education[:10000],
        "experience": experience[:12000],
        "skills": skills[:5000],
        "projects": projects[:10000],
        "certifications": certifications[:5000],
    }
    return data, extracted


@login_required
def easy_start(request):
    resumes = BuilderResume.objects.filter(user=request.user).order_by("-updated_at")[:20]
    readiness = []
    for resume in resumes:
        status = _career_readiness(resume)
        readiness.append({"resume": resume, "score": status["score"], "missing": status["missing"]})
    return render(request, "resumes/easy_start.html", {"resume_readiness": readiness, "resume_count": BuilderResume.objects.filter(user=request.user).count()})


@login_required
@require_http_methods(["GET", "POST"])
def quick_create(request):
    """Fast guided creation with a live browser preview and safe local summary."""
    if request.method == "POST":
        post_data = request.POST.copy()
        summary_suggested = not _text(post_data.get("professional_summary"))
        if summary_suggested:
            post_data["professional_summary"] = _suggest_summary(post_data)
        form = BuilderResumeForm(post_data)
        if form.is_valid():
            resume = form.save(commit=False)
            resume.user = request.user
            resume.status = "draft"
            resume.save()
            if summary_suggested:
                messages.success(request, "Your draft is ready with a locally generated summary suggestion. Review and edit every detail before using it.")
            else:
                messages.success(request, "Your resume draft is ready. Review all details before using it.")
            return redirect("resumes:builder_preview", pk=resume.pk)
        messages.error(request, "Please correct the highlighted fields.")
    else:
        form = BuilderResumeForm()

    return render(request, "resumes/quick_create.html", {"form": form, "editing": False})


@login_required
@require_http_methods(["GET", "POST"])
def import_resume(request):
    """Parse a PDF/DOCX into editable BuilderResume fields; never auto-publish."""
    form = BuilderResumeForm()
    extracted_preview = ""
    show_review = False

    if request.method == "POST" and request.POST.get("action") == "save_import":
        form = BuilderResumeForm(request.POST)
        show_review = True
        if form.is_valid():
            resume = form.save(commit=False)
            resume.user = request.user
            resume.status = "draft"
            resume.save()
            messages.success(request, "Imported resume saved as a draft. Please check every extracted field for accuracy.")
            return redirect("resumes:builder_edit", pk=resume.pk)
        messages.error(request, "Please correct the highlighted fields before saving.")

    elif request.method == "POST" and request.POST.get("action") == "extract":
        uploaded = request.FILES.get("resume_file")
        if not uploaded:
            messages.error(request, "Choose a PDF or DOCX file first.")
        else:
            try:
                extracted = _extract_resume_text(uploaded)
                initial, extracted_preview = _prefill_from_resume_text(extracted)
                form = BuilderResumeForm(initial=initial)
                show_review = True
                messages.success(request, "Text extracted. Review and correct the fields below, then save the imported draft.")
            except (ValueError, RuntimeError) as exc:
                messages.error(request, str(exc))

    return render(request, "resumes/import_resume.html", {"form": form, "extracted_preview": extracted_preview, "show_review": show_review})


@login_required
def resume_completion(request, pk):
    resume = get_object_or_404(BuilderResume, pk=pk, user=request.user)
    readiness = _career_readiness(resume)
    return render(request, "resumes/resume_completion.html", {"resume": resume, **readiness})


_STOP_WORDS = {
    "and", "the", "for", "with", "you", "your", "our", "are", "will", "this", "that", "from", "have", "has", "had", "who", "what", "when", "where", "why", "how", "their", "they", "them", "a", "an", "to", "of", "in", "on", "at", "as", "by", "or", "is", "be", "we", "our", "can", "may", "must", "should", "work", "role", "team", "years", "year", "experience", "required", "preferred", "ability", "skills", "responsibilities", "candidate", "job", "position", "using", "knowledge", "strong", "good", "excellent", "including", "such", "other", "all", "more", "able", "within", "across", "per", "etc"
}


def _keywords(text, limit=35):
    tokens = re.findall(r"[A-Za-z][A-Za-z+#.]{1,30}", (text or "").lower())
    counts = Counter(token.strip(".+#") for token in tokens)
    ranked = [word for word, count in counts.most_common() if len(word) > 2 and word not in _STOP_WORDS and not word.isdigit()]
    return ranked[:limit]


@login_required
@require_http_methods(["GET", "POST"])
def job_tailor(request):
    resumes = BuilderResume.objects.filter(user=request.user).order_by("-updated_at")
    result = None

    if request.method == "POST":
        resume_id = _text(request.POST.get("resume_id"))
        job_description = _text(request.POST.get("job_description"))
        target_role = _text(request.POST.get("target_role"))

        if not resume_id or not job_description:
            messages.error(request, "Select a saved resume and paste the job description.")
        elif len(job_description) > 20000:
            messages.error(request, "Please keep the job description under 20,000 characters.")
        else:
            original = get_object_or_404(BuilderResume, pk=resume_id, user=request.user)
            role = target_role or original.target_role or "Target role"
            resume_text = " ".join([
                original.target_role or "", original.professional_summary or "", original.education or "",
                original.experience or "", original.skills or "", original.projects or "",
                original.certifications or "",
            ]).lower()
            jd_keywords = _keywords(job_description, limit=40)
            matched = [word for word in jd_keywords if re.search(r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])", resume_text)]
            missing = [word for word in jd_keywords if word not in matched]
            coverage = round(len(matched) * 100 / len(jd_keywords)) if jd_keywords else 0
            result = {"matched": matched, "missing": missing, "coverage": coverage, "role": role}

            if request.POST.get("create_version") == "yes":
                title = f"{(original.title or original.full_name or 'Resume')[:55]} - {role[:55]} Version"[:150]
                # Clone only known BuilderResume fields. Original remains unchanged.
                clone_fields = [
                    "career_level", "full_name", "email", "phone", "location", "linkedin", "portfolio",
                    "github", "professional_summary", "education", "experience", "skills", "projects",
                    "certifications",
                ]
                payload = {field: getattr(original, field) for field in clone_fields if hasattr(original, field)}
                payload.update({"user": request.user, "title": title, "target_role": role[:150], "job_description": job_description, "status": "draft"})
                version = BuilderResume.objects.create(**payload)
                messages.success(request, "A separate job-targeted draft was created. Your original resume was not changed.")
                return redirect("resumes:builder_edit", pk=version.pk)

    return render(request, "resumes/job_tailor.html", {
        "resumes": resumes,
        "result": result,
        "selected_resume_id": _text(request.POST.get("resume_id")) if request.method == "POST" else "",
        "target_role": _text(request.POST.get("target_role")) if request.method == "POST" else "",
        "job_description": _text(request.POST.get("job_description")) if request.method == "POST" else "",
    })
