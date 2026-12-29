import os

import re

from io import BytesIO




from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.exceptions import ValidationError

from django.core.validators import validate_email

from django.db.models import Q

from django.http import Http404

from django.shortcuts import get_object_or_404, redirect, render

from django.views.decorators.http import require_POST



from .forms import BuilderResumeForm, ResumeForm
from .agents.views import (
    interview_coach_home,
    interview_coach_feature_action as agent_interview_coach_feature_action,
)

from .models import BuilderResume, InterviewPractice, Resume





# ============================================================

# SIX CAREER FEATURES

# ============================================================



FEATURE_PAGES = {

    "architect": {

        "number": "01 / CREATE",

        "title": "AI Resume Architect",

        "description": (

            "Build professional and ATS-friendly resumes "

            "with AI assistance."

        ),

        "tools": [

            "Create a resume from scratch",

            "Upload PDF or DOCX resume",

            "Generate professional summaries",

            "Improve project descriptions",

            "Choose professional templates",

            "Preview and download resumes",

        ],

    },



    "ats-intelligence": {

        "number": "02 / ANALYZE",

        "title": "ATS Intelligence",

        "description": "Analyze your resume and improve ATS compatibility.",

        "tools": [

            "ATS compatibility estimation",

            "Keyword analysis",

            "Missing section detection",

            "Formatting review",

            "Improvement recommendations",

            "ATS report",

        ],

    },



    "job-match": {

        "number": "03 / MATCH",

        "title": "Job Match AI",

        "description": "Compare your resume with a target job description.",

        "tools": [

            "Paste job description",

            "Compare your skills",

            "Find missing keywords",

            "Analyze experience",

            "Get recommendations",

            "Create job-specific resume versions",

        ],

    },



    "skill-enhancer": {

        "number": "04 / IMPROVE",

        "title": "Smart Skill Enhancer",

        "description": "Improve project descriptions and professional skills.",

        "tools": [

            "Rewrite project descriptions",

            "Improve grammar",

            "Suggest technical skills",

            "Generate achievement statements",

            "Improve action verbs",

            "Compare original and improved content",

        ],

    },



    "interview-coach": {

        "number": "05 / PREPARE",

        "title": "AI Interview Coach",

        "description": "Practice interviews using personalized questions.",

        "tools": [

            "Technical questions",

            "HR questions",

            "Behavioral questions",

            "Voice and text practice",

            "Answer feedback",

            "Interview history",

        ],

    },



    "career-vault": {

        "number": "06 / MANAGE",

        "title": "Career Vault",

        "description": "Manage your resumes and career documents.",

        "tools": [

            "Save multiple resumes",

            "Edit saved resumes",

            "Resume history",

            "Download documents",

            "Save GitHub and portfolio links",

            "Manage certificates",

        ],

    },

}





# ============================================================

# FEATURE DETAIL PAGE

# ============================================================



def feature_detail(request, feature_slug):



    feature = FEATURE_PAGES.get(feature_slug)



    if feature is None:

        raise Http404("Career feature not found.")



    # Architect gets its own functional workspace.

    if feature_slug == "architect":



        resumes = BuilderResume.objects.none()

        total_resumes = 0



        if request.user.is_authenticated:

            resumes = BuilderResume.objects.filter(

                user=request.user

            )

            total_resumes = resumes.count()



        return render(

            request,

            "resumes/architect.html",

            {

                "feature": feature,

                "resumes": resumes[:5],

                "total_resumes": total_resumes,

            },

        )


    # ATS Intelligence has its own workspace with six clickable tools.
    if feature_slug == "ats-intelligence":
        return render(
            request,
            "resumes/ats_intelligence.html",
            {"feature": feature},
        )

    # Job Match AI has its own workspace with six interactive tools.
    if feature_slug == "job-match":
        return render(
            request,
            "resumes/job_match.html",
            {"feature": feature},
        )

    # Smart Skill Enhancer has its own workspace with six interactive tools.
    if feature_slug == "skill-enhancer":
        return render(
            request,
            "resumes/skill_enhancer.html",
            {"feature": feature},
        )

    # AI Interview Coach uses the local multi-agent workspace.
    if feature_slug == "interview-coach":
        return interview_coach_home(request)


    return render(

        request,

        "resumes/feature_detail.html",

        {

            "feature": feature,

            "feature_slug": feature_slug,

        },

    )





# ============================================================

# HELPER: GET USER'S OWN RESUME

# ============================================================



def get_user_resume(request, pk):



    return get_object_or_404(

        BuilderResume,

        pk=pk,

        user=request.user,

    )





# ============================================================

# HELPER: GENERATE PROFESSIONAL SUMMARY

# ============================================================



# ============================================================
# FREE LOCAL RESUME HELPERS
# No paid API, API key, external service or internet connection.
# ============================================================


def clean_summary_text(value, max_chars=500):
    """Normalize candidate-provided text without inventing facts."""
    value = re.sub(r"\s+", " ", str(value or "")).strip()
    if len(value) > max_chars:
        value = value[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:-") + "..."
    return value


def get_resume_skills(value):
    """Return unique skills from comma-, semicolon- or line-separated text."""
    items = re.split(r"[,;\n|•]+", str(value or ""))
    result = []
    seen = set()

    for item in items:
        skill = clean_summary_text(item, max_chars=80)
        key = skill.casefold()
        if skill and key not in seen:
            result.append(skill)
            seen.add(key)

    return result[:15]


def generate_builder_summary(resume):
    """
    Build a professional, ATS-readable summary from saved resume details.

    This is a local rule-based generator, not a generative language model.
    It uses only information entered by the candidate and does not call OpenAI.
    """
    name = clean_summary_text(getattr(resume, "full_name", ""), 120)
    role = clean_summary_text(getattr(resume, "target_role", ""), 150)
    education = clean_summary_text(getattr(resume, "education", ""))
    experience = clean_summary_text(getattr(resume, "experience", ""))
    projects = clean_summary_text(getattr(resume, "projects", ""))
    certifications = clean_summary_text(getattr(resume, "certifications", ""))
    career_level = ""

    display_level = getattr(resume, "get_career_level_display", None)
    if callable(display_level):
        career_level = clean_summary_text(display_level(), 60)

    skills = get_resume_skills(getattr(resume, "skills", ""))

    if not any([role, education, experience, projects, skills, certifications]):
        raise ValueError(
            "Please add at least a target role, education, skills, "
            "experience, projects or certifications before generating "
            "your professional summary."
        )

    sentences = []

    if name and role:
        article = "an" if role[:1].lower() in "aeiou" else "a"
        sentences.append(f"{name} is targeting opportunities as {article} {role}.")
    elif name:
        sentences.append(f"{name} is building a professional profile.")
    elif role:
        article = "an" if role[:1].lower() in "aeiou" else "a"
        sentences.append(f"Candidate targeting professional opportunities as {article} {role}.")

    if career_level:
        sentences.append(f"Career level: {career_level}.")

    if education:
        sentences.append(f"Educational background: {education}.")

    if skills:
        if len(skills) == 1:
            skill_text = skills[0]
        elif len(skills) == 2:
            skill_text = f"{skills[0]} and {skills[1]}"
        else:
            skill_text = ", ".join(skills[:-1]) + f" and {skills[-1]}"
        sentences.append(f"Core skills include {skill_text}.")

    if experience:
        sentences.append(f"Experience includes {experience}.")

    if projects:
        sentences.append(f"Project work includes {projects}.")

    if certifications:
        sentences.append(f"Certifications include {certifications}.")

    return " ".join(sentences)


def improve_project_description(project_description):
    """Lightly polish and format project text without inventing achievements."""
    text = str(project_description or "").strip()
    if not text:
        raise ValueError("Enter your original project description.")

    if len(text) > 12000:
        raise ValueError("Please keep the project description under 12,000 characters.")

    # Prefer the user's existing line breaks. If they supplied one paragraph,
    # split it into sentences to make the result easier to scan.
    raw_items = [line.strip() for line in text.splitlines() if line.strip()]
    if len(raw_items) <= 1:
        raw_items = re.split(r"(?<=[.!?])\s+", text)

    bullets = []
    for item in raw_items:
        item = re.sub(r"^\s*(?:[-*•]+|\d+[.)])\s*", "", item).strip()
        item = re.sub(r"\s+", " ", item)
        if not item:
            continue

        # Remove first-person phrasing while retaining the candidate's claim.
        item = re.sub(r"^I have\s+", "", item, flags=re.IGNORECASE)
        item = re.sub(r"^I had\s+", "", item, flags=re.IGNORECASE)
        item = re.sub(r"^I\s+", "", item, flags=re.IGNORECASE)
        item = item[0].upper() + item[1:] if item else item

        if item and item[-1] not in ".!?":
            item += "."

        if item:
            bullets.append(item)

    if not bullets:
        raise ValueError("No usable project text was found.")

    return "\n".join(f"• {item}" for item in bullets)


def generate_local_resume_content(resume):
    """Create a plain-text resume document from the legacy Resume form."""
    lines = []
    full_name = clean_summary_text(getattr(resume, "full_name", ""), 150)
    target_role = clean_summary_text(getattr(resume, "target_role", ""), 150)

    if full_name:
        lines.append(full_name.upper())
    if target_role:
        lines.append(target_role)

    contact = [
        clean_summary_text(getattr(resume, "email", ""), 150),
        clean_summary_text(getattr(resume, "phone", ""), 50),
        clean_summary_text(getattr(resume, "location", ""), 150),
    ]
    contact = [item for item in contact if item]
    if contact:
        lines.append(" | ".join(contact))

    sections = [
        ("PROFESSIONAL SUMMARY", "professional_summary"),
        ("EDUCATION", "education"),
        ("EXPERIENCE", "experience"),
        ("SKILLS", "skills"),
        ("PROJECTS", "projects"),
        ("CERTIFICATIONS", "certifications"),
    ]

    for heading, field_name in sections:
        value = clean_summary_text(getattr(resume, field_name, ""), 5000)
        if value:
            lines.extend(["", heading, value])

    if len(lines) <= 1:
        raise ValueError("Add resume details before generating the resume content.")

    return "\n".join(lines).strip()


# EXISTING AI RESUME GENERATOR

# ============================================================



def create_resume(request):



    if request.method == "POST":



        form = ResumeForm(request.POST)



        if form.is_valid():



            resume = form.save(commit=False)



            if request.user.is_authenticated:

                resume.created_by = request.user



            resume.save()



            try:



                generated_text = generate_local_resume_content(resume)



                resume.generated_content = generated_text

                resume.save()



                messages.success(

                    request,

                    "Your resume content was prepared using the free local generator. No API credits were used.",

                )



            except Exception:



                messages.error(

                    request,

                    "Resume saved, but AI generation failed. "

                    "Check your AI configuration and try again.",

                )



            return redirect(

                "resumes:resume_preview",

                resume_id=resume.id,

            )



    else:



        form = ResumeForm()



    return render(

        request,

        "resumes/create_resume.html",

        {"form": form},

    )





# ============================================================

# EXISTING RESUME PREVIEW

# ============================================================



def resume_preview(request, resume_id):



    resume = get_object_or_404(

        Resume,

        id=resume_id,

    )



    if resume.created_by_id:



        if not request.user.is_authenticated:

            return redirect("accounts:login")



        if resume.created_by_id != request.user.id:

            return redirect("home")



    return render(

        request,

        "resumes/resume_preview.html",

        {"resume": resume},

    )





# ============================================================

# EXISTING RESUME HISTORY

# ============================================================



def resume_history(request):



    if request.user.is_authenticated:



        resumes = Resume.objects.filter(

            created_by=request.user

        )



    else:



        resumes = Resume.objects.none()



    return render(

        request,

        "resumes/resume_history.html",

        {"resumes": resumes},

    )





# ============================================================

# BUILDER: CREATE RESUME

# ============================================================



@login_required

def builder_create(request):



    if request.method == "POST":



        form = BuilderResumeForm(request.POST)



        if form.is_valid():



            resume = form.save(commit=False)

            resume.user = request.user



            action = request.POST.get(

                "action",

                "draft",

            )



            resume.status = "draft"

            resume.save()



            if action == "draft":



                messages.success(

                    request,

                    "Resume draft saved successfully!",

                )



                return redirect(

                    "resumes:builder_preview",

                    pk=resume.pk,

                )



            if action == "generate":



                try:



                    summary = generate_builder_summary(resume)



                    resume.professional_summary = summary

                    resume.status = "completed"

                    resume.save()



                    messages.success(

                        request,

                        "Professional summary generated using the free local generator. No API credits used!",

                    )



                except Exception as exc:



                    resume.status = "draft"

                    resume.save()



                    messages.error(

                        request,

                        f"Resume saved as draft. Local summary could not be generated: {exc}",

                    )



                return redirect(

                    "resumes:builder_preview",

                    pk=resume.pk,

                )



            messages.error(

                request,

                "Invalid form action.",

            )



            return redirect("resumes:builder_create")



    else:



        form = BuilderResumeForm()



    return render(

        request,

        "resumes/builder.html",

        {

            "form": form,

            "editing": False,

        },

    )





# ============================================================

# BUILDER: EDIT RESUME

# ============================================================



@login_required

def builder_edit(request, pk):



    resume = get_user_resume(request, pk)



    if request.method == "POST":



        form = BuilderResumeForm(

            request.POST,

            instance=resume,

        )



        if form.is_valid():



            saved_resume = form.save(commit=False)



            action = request.POST.get(

                "action",

                "draft",

            )



            saved_resume.status = "draft"

            saved_resume.save()



            if action == "draft":



                messages.success(

                    request,

                    "Resume updated successfully!",

                )



                return redirect(

                    "resumes:builder_preview",

                    pk=saved_resume.pk,

                )



            if action == "generate":



                try:



                    summary = generate_builder_summary(

                        saved_resume

                    )



                    saved_resume.professional_summary = summary

                    saved_resume.status = "completed"

                    saved_resume.save()



                    messages.success(

                        request,

                        "Resume updated and professional summary generated using the free local generator!",

                    )



                except Exception as exc:



                    saved_resume.status = "draft"

                    saved_resume.save()



                    messages.error(

                        request,

                        f"Resume saved, but the local summary could not be generated: {exc}",

                    )



                return redirect(

                    "resumes:builder_preview",

                    pk=saved_resume.pk,

                )



    else:



        form = BuilderResumeForm(instance=resume)



    return render(

        request,

        "resumes/builder.html",

        {

            "form": form,

            "resume": resume,

            "editing": True,

        },

    )





# ============================================================

# BUILDER: REGENERATE SUMMARY

# ============================================================



@login_required

@require_POST

def builder_ai_summary(request, pk):



    resume = get_user_resume(request, pk)



    try:



        resume.professional_summary = generate_builder_summary(resume)

        resume.status = "completed"

        resume.save()



        messages.success(

            request,

            "Free local professional summary generated successfully!",

        )



    except Exception as exc:



        messages.error(

            request,

            f"Could not generate the local summary: {exc}",

        )



    return redirect(

        "resumes:builder_preview",

        pk=pk,

    )





# ============================================================

# BUILDER: PREVIEW

# ============================================================



@login_required

def builder_preview(request, pk):



    resume = get_user_resume(request, pk)



    return render(

        request,

        "resumes/preview.html",

        {"resume": resume},

    )



# ============================================================
# AI INTERVIEW COACH - SIX FUNCTIONAL FEATURES
# Local question bank and rule-based answer feedback
# ============================================================

INTERVIEW_COACH_FEATURES = {
    "technical-questions": {
        "title": "Technical Questions",
        "description": "Practice questions related to your target role and saved technical skills.",
    },
    "hr-questions": {
        "title": "HR Questions",
        "description": "Prepare for common HR and introduction questions.",
    },
    "behavioral-questions": {
        "title": "Behavioral Questions",
        "description": "Practice experience-based questions using the STAR method.",
    },
    "voice-text-practice": {
        "title": "Voice and Text Practice",
        "description": "Listen to interview questions and answer using voice or text.",
    },
    "answer-feedback": {
        "title": "Answer Feedback",
        "description": "Review your answer for structure, relevance and clarity.",
    },
    "interview-history": {
        "title": "Interview History",
        "description": "Review your previously saved interview questions and answers.",
    },
}


# ------------------------------------------------------------
# QUESTION BANK
# ------------------------------------------------------------

INTERVIEW_QUESTION_BANKS = {

    "technical-questions": [
        "Explain the difference between a list and a tuple in Python.",
        "How does exception handling work in Python?",
        "Explain Django's request-response cycle.",
        "What is Django ORM?",
        "What is the difference between GET and POST requests?",
        "Explain SQL joins with an example.",
        "What is a REST API?",
        "How do you test and debug a web application?",
        "How would you secure a Django login system?",
        "Explain the architecture of one technical project you developed.",
    ],

    "hr-questions": [
        "Tell me about yourself.",
        "Why are you interested in this job?",
        "What are your greatest strengths?",
        "What is one area you are working to improve?",
        "Why should we hire you?",
        "Where do you see yourself in the next two years?",
        "Describe your ideal working environment.",
        "Tell me about a project you are proud of.",
    ],

    "behavioral-questions": [
        "Describe a difficult problem you faced and how you solved it.",
        "Tell me about a time you learned a new technology quickly.",
        "Describe a time you received constructive feedback.",
        "Tell me about a time you worked in a team.",
        "Describe a mistake you made and what you learned.",
        "How have you handled competing priorities or deadlines?",
        "Tell me about a time you took initiative.",
        "Describe a disagreement you had about a technical decision.",
    ],
}


# ------------------------------------------------------------
# QUESTION SELECTION
# ------------------------------------------------------------

def interview_questions_for_resume(feature, resume=None):

    if feature == "voice-text-practice":

        questions = (
            INTERVIEW_QUESTION_BANKS["technical-questions"][:4]
            + INTERVIEW_QUESTION_BANKS["hr-questions"][:3]
            + INTERVIEW_QUESTION_BANKS["behavioral-questions"][:3]
        )

    else:

        questions = list(
            INTERVIEW_QUESTION_BANKS.get(feature, [])
        )

    # Add questions based on saved resume skills.
    if feature == "technical-questions" and resume:

        skills = re.split(
            r"[,;\n|•]+",
            str(resume.skills or "")
        )

        for skill in [
            item.strip()
            for item in skills
            if item.strip()
        ][:5]:

            questions.append(
                f"Explain how you have used {skill} in a project, assignment or practical task."
            )

    return list(dict.fromkeys(questions))[:18]


# ------------------------------------------------------------
# ANSWER EVALUATION
# ------------------------------------------------------------

def evaluate_interview_answer(answer, question, resume=None):

    answer = str(answer or "").strip()

    words = re.findall(
        r"\b[\w+#.-]+\b",
        answer
    )

    word_count = len(words)
    lower = answer.casefold()

    score = 0
    feedback = []
    suggestions = []

    # 1. Answer completeness: 30 points.

    if word_count >= 60:

        score += 30

        feedback.append(
            "Your answer includes enough detail to explain your thinking."
        )

    elif word_count >= 30:

        score += 22

        suggestions.append(
            "Add one more specific example or detail."
        )

    elif word_count >= 12:

        score += 14

        suggestions.append(
            "Explain the situation, your actions and the outcome."
        )

    else:

        score += 5

        suggestions.append(
            "Your answer is very brief. Expand it with a clear example."
        )

    # 2. Structure: 25 points.

    structure_terms = (
        "situation",
        "task",
        "action",
        "result",
        "example",
        "because",
        "outcome",
        "project",
    )

    structure_hits = sum(
        1
        for term in structure_terms
        if term in lower
    )

    if structure_hits >= 3:

        score += 25

        feedback.append(
            "Your answer contains useful context and example details."
        )

    elif structure_hits >= 1:

        score += 17

        suggestions.append(
            "Make your answer structure clearer using Situation, Task, Action and Result."
        )

    else:

        score += 8

        suggestions.append(
            "Try the STAR method: Situation, Task, Action and Result."
        )

    # 3. Resume relevance: 25 points.

    resume_terms = set()

    if resume:

        profile_text = " ".join([
            str(resume.target_role or ""),
            str(resume.skills or ""),
            str(resume.projects or ""),
            str(resume.experience or ""),
        ]).casefold()

        candidates = re.findall(
            r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}",
            profile_text
        )

        resume_terms = {
            term.casefold()
            for term in candidates
        }

    answer_terms = {
        term.casefold()
        for term in re.findall(
            r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}",
            answer
        )
    }

    matched_terms = answer_terms & resume_terms

    if matched_terms:

        score += min(
            25,
            10 + 5 * len(matched_terms)
        )

        feedback.append(
            "Your answer connects with information in your saved resume."
        )

    else:

        score += 8

        suggestions.append(
            "Where relevant, connect your response to an actual project, skill or experience from your resume."
        )

    # 4. Clarity and length: 20 points.

    sentence_count = len([
        sentence
        for sentence in re.split(r"[.!?]+", answer)
        if sentence.strip()
    ])

    if 2 <= sentence_count <= 7 and 30 <= word_count <= 180:

        score += 20

        feedback.append(
            "Your answer has a reasonably focused length."
        )

    elif word_count > 180:

        score += 12

        suggestions.append(
            "Consider shortening your answer and highlighting the most important details."
        )

    elif sentence_count <= 1:

        score += 8

        suggestions.append(
            "Use two or more clear sentences so the interviewer can follow your explanation."
        )

    else:

        score += 14

    score = min(100, score)

    if not feedback:

        feedback.append(
            "Your answer has been recorded for review."
        )

    if not suggestions:

        suggestions.append(
            "Practice delivering the answer naturally and prepare to explain the details you mention."
        )

    return {
        "score": score,
        "word_count": word_count,
        "feedback": feedback,
        "suggestions": suggestions,
        "summary": " / ".join(feedback),
    }


# ------------------------------------------------------------
# MAIN INTERVIEW COACH VIEW
# ------------------------------------------------------------

@login_required
def interview_coach_feature_action(request, feature):

    if feature not in INTERVIEW_COACH_FEATURES:

        raise Http404(
            "Interview Coach feature not found."
        )

    # FEATURE 6: INTERVIEW HISTORY

    if feature == "interview-history":

        history = InterviewPractice.objects.filter(
            user=request.user
        ).select_related(
            "resume"
        ).order_by(
            "-created_at"
        )[:100]

        return render(
            request,
            "resumes/interview_coach_detail.html",
            {
                "feature": INTERVIEW_COACH_FEATURES[feature],
                "feature_slug": feature,
                "is_history": True,
                "history": history,
            },
        )

    # The user can only choose their own resumes.

    resumes = BuilderResume.objects.filter(
        user=request.user
    ).order_by("-updated_at")

    selected_resume_id = ""
    selected_question = ""
    answer_text = ""
    result = None

    question_options = interview_questions_for_resume(
        feature
    )

    # PROCESS ANSWER

    if request.method == "POST":

        selected_resume_id = str(
            request.POST.get("resume_id", "")
        ).strip()

        selected_question = str(
            request.POST.get("question", "")
        ).strip()

        answer_text = str(
            request.POST.get("answer", "")
        ).strip()

        if not selected_resume_id:

            messages.error(
                request,
                "Please select one of your saved resumes."
            )

        else:

            resume = get_object_or_404(
                BuilderResume,
                pk=selected_resume_id,
                user=request.user,
            )

            question_options = interview_questions_for_resume(
                feature,
                resume
            )

            # Custom question for the feedback feature.

            if feature == "answer-feedback":

                selected_question = str(
                    request.POST.get("custom_question", "")
                ).strip()

            elif selected_question not in question_options:

                selected_question = (
                    question_options[0]
                    if question_options
                    else ""
                )

            if not selected_question:

                messages.error(
                    request,
                    "Choose or enter an interview question."
                )

            elif not answer_text:

                messages.error(
                    request,
                    "Enter or dictate your answer before submitting."
                )

            elif len(answer_text) > 12000:

                messages.error(
                    request,
                    "Please keep your answer under 12,000 characters."
                )

            else:

                evaluation = evaluate_interview_answer(
                    answer_text,
                    selected_question,
                    resume
                )

                # Save practice history.

                record = InterviewPractice.objects.create(
                    user=request.user,
                    resume=resume,
                    category=feature,
                    question=selected_question,
                    answer=answer_text,
                    score=evaluation["score"],
                    feedback=(
                        "Feedback:\n- "
                        + "\n- ".join(evaluation["feedback"])
                        + "\n\nSuggestions:\n- "
                        + "\n- ".join(evaluation["suggestions"])
                    ),
                )

                result = {
                    **evaluation,
                    "record_id": record.pk,
                    "question": selected_question,
                    "answer": answer_text,
                }

                messages.success(
                    request,
                    "Your practice answer was saved in Interview History."
                )

    if not selected_question and question_options:

        selected_question = question_options[0]

    return render(
        request,
        "resumes/interview_coach_detail.html",
        {
            "feature": INTERVIEW_COACH_FEATURES[feature],
            "feature_slug": feature,
            "resumes": resumes,
            "selected_resume_id": selected_resume_id,
            "question_options": question_options,
            "selected_question": selected_question,
            "answer_text": answer_text,
            "result": result,
            "is_history": False,
        }
    )


# ============================================================

# BUILDER: HISTORY

# ============================================================



@login_required

def builder_history(request):



    resumes = BuilderResume.objects.filter(

        user=request.user

    ).order_by("-updated_at")



    query = request.GET.get("q", "").strip()



    if query:



        resumes = resumes.filter(

            Q(full_name__icontains=query)

            | Q(target_role__icontains=query)

            | Q(title__icontains=query)

        )



    return render(

        request,

        "resumes/history.html",

        {

            "resumes": resumes,

            "query": query,

            "total_count": resumes.count(),

        },

    )





# ============================================================

# BUILDER: DELETE

# ============================================================



@login_required

@require_POST

def builder_delete(request, pk):



    resume = get_user_resume(request, pk)



    resume.delete()



    messages.success(

        request,

        "Resume deleted successfully!",

    )



    return redirect("resumes:builder_history")





# ============================================================

# BUILDER: ATS KEYWORD ANALYSIS

# This is an estimated keyword-overlap score, not a certified ATS score.

# ============================================================



@login_required

def builder_ats_analysis(request, pk):



    resume = get_user_resume(request, pk)



    job_text = (resume.job_description or "").lower()



    if not job_text.strip():



        messages.warning(

            request,

            "Add a job description before ATS analysis.",

        )



        return redirect(

            "resumes:builder_preview",

            pk=pk,

        )



    resume_text = " ".join([

        resume.target_role or "",

        resume.professional_summary or "",

        resume.education or "",

        resume.experience or "",

        resume.skills or "",

        resume.projects or "",

        resume.certifications or "",

    ]).lower()



    words = re.findall(

        r"[a-zA-Z0-9+#.]+",

        job_text,

    )



    stop_words = {

        "the", "and", "for", "with", "you",

        "your", "our", "are", "will", "this",

        "that", "from", "have", "has", "who",

        "what", "about", "into", "years", "their",

        "they", "them", "job", "role", "work",

        "year", "using", "such",

    }



    keywords = {

        word

        for word in words

        if len(word) > 2 and word not in stop_words

    }



    matched = []



    for keyword in sorted(keywords):



        pattern = (

            r"(?<![a-zA-Z0-9])"

            + re.escape(keyword)

            + r"(?![a-zA-Z0-9])"

        )



        if re.search(pattern, resume_text):

            matched.append(keyword)



    missing = sorted(

        keywords - set(matched)

    )



    score = (

        round(len(matched) / len(keywords) * 100)

        if keywords

        else 0

    )



    resume.ats_score = score

    resume.save()



    return render(

        request,

        "resumes/ats_result.html",

        {

            "resume": resume,

            "score": score,

            "matched": matched,

            "missing": missing,

        },

    )





# ============================================================

# BUILDER: PRINT / SAVE AS PDF

# ============================================================



@login_required

def builder_download(request, pk):



    resume = get_user_resume(request, pk)



    return render(

        request,

        "resumes/preview.html",

        {

            "resume": resume,

            "print_mode": True,

        },

    )





# ============================================================

# AI RESUME ARCHITECT: COMMON AI HELPER

# ============================================================



# AI RESUME ARCHITECT: UPLOAD PDF OR DOCX

# ============================================================



@login_required

def architect_upload(request):



    # Save extracted resume as a draft.

    if (

        request.method == "POST"

        and request.POST.get("action") == "save"

    ):



        extracted_text = request.session.get(

            "architect_import_text",

            "",

        )



        if not extracted_text:



            messages.error(

                request,

                "Upload session expired. Please upload again.",

            )



            return redirect("resumes:architect_upload")



        full_name = request.POST.get(

            "full_name",

            "",

        ).strip()



        email = request.POST.get(

            "email",

            "",

        ).strip()



        phone = request.POST.get(

            "phone",

            "",

        ).strip()



        target_role = request.POST.get(

            "target_role",

            "",

        ).strip()



        if not full_name or not email:



            messages.error(

                request,

                "Name and email are required.",

            )



            return redirect("resumes:architect_upload")



        try:

            validate_email(email)



        except ValidationError:



            messages.error(

                request,

                "Enter a valid email address.",

            )



            return redirect("resumes:architect_upload")



        resume = BuilderResume.objects.create(

            user=request.user,

            title=f"{full_name} - Imported Resume",

            career_level="experienced",

            full_name=full_name[:150],

            email=email,

            phone=phone[:30],

            target_role=target_role[:150],

            experience=extracted_text[:30000],

            status="draft",

        )



        request.session.pop(

            "architect_import_text",

            None,

        )



        request.session.pop(

            "architect_import_filename",

            None,

        )



        messages.success(

            request,

            "Resume imported. Review and organize your draft.",

        )



        return redirect(

            "resumes:builder_edit",

            pk=resume.pk,

        )



    # Extract text from the uploaded file.

    if request.method == "POST":



        uploaded = request.FILES.get("resume_file")



        if not uploaded:



            messages.error(

                request,

                "Choose a PDF or DOCX file.",

            )



            return redirect("resumes:architect_upload")



        if uploaded.size > 8 * 1024 * 1024:



            messages.error(

                request,

                "Maximum file size is 8 MB.",

            )



            return redirect("resumes:architect_upload")



        extension = os.path.splitext(

            uploaded.name

        )[1].lower()



        file_bytes = uploaded.read()



        try:



            if extension == ".pdf":



                from pypdf import PdfReader



                reader = PdfReader(BytesIO(file_bytes))



                extracted_text = "\n".join(

                    page.extract_text() or ""

                    for page in reader.pages[:30]

                )



            elif extension == ".docx":



                from docx import Document



                document = Document(BytesIO(file_bytes))



                text_parts = [

                    paragraph.text

                    for paragraph in document.paragraphs

                    if paragraph.text.strip()

                ]



                for table in document.tables:



                    for row in table.rows:



                        text_parts.append(

                            " | ".join(

                                cell.text

                                for cell in row.cells

                            )

                        )



                extracted_text = "\n".join(text_parts)



            else:



                messages.error(

                    request,

                    "Only PDF and DOCX files are supported.",

                )



                return redirect("resumes:architect_upload")



        except ImportError:



            messages.error(

                request,

                "Install readers using: pip install pypdf python-docx",

            )



            return redirect("resumes:architect_upload")



        except Exception as exc:



            messages.error(

                request,

                f"Could not read this file: {exc}",

            )



            return redirect("resumes:architect_upload")



        extracted_text = extracted_text.strip()[:30000]



        if not extracted_text:



            messages.error(

                request,

                "No text extracted. Scanned PDFs require OCR.",

            )



            return redirect("resumes:architect_upload")



        email_match = re.search(

            r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}",

            extracted_text,

            re.IGNORECASE,

        )



        phone_match = re.search(

            r"\+?\d[\d\s().-]{7,}\d",

            extracted_text,

        )



        first_line = next(

            (

                line.strip()

                for line in extracted_text.splitlines()

                if line.strip()

            ),

            "",

        )



        if "@" in first_line or len(first_line) > 100:

            first_line = ""



        request.session["architect_import_text"] = extracted_text



        request.session["architect_import_filename"] = uploaded.name



        return render(

            request,

            "resumes/upload_resume.html",

            {

                "review": True,

                "extracted_text": extracted_text,

                "filename": uploaded.name,

                "full_name": first_line,

                "email": (

                    email_match.group(0)

                    if email_match

                    else request.user.email

                ),

                "phone": (

                    phone_match.group(0)

                    if phone_match

                    else ""

                ),

            },

        )



    return render(

        request,

        "resumes/upload_resume.html",

        {"review": False},

    )





# ============================================================

# AI RESUME ARCHITECT: SUMMARY PAGE

# ============================================================



@login_required

def architect_summary_hub(request):



    resumes = BuilderResume.objects.filter(

        user=request.user

    ).order_by("-updated_at")



    return render(

        request,

        "resumes/summary_hub.html",

        {"resumes": resumes},

    )





# ============================================================

# AI RESUME ARCHITECT: GENERATE SUMMARY

# ============================================================

@login_required

@require_POST

def architect_summaries(request):



    resume_id = request.POST.get("resume_id", "").strip()



    if not resume_id:

        messages.error(request, "Please select a resume.")

        return redirect("resumes:architect_summary_hub")



    # Verify that this resume belongs to the logged-in user.

    try:

        resume = get_user_resume(request, int(resume_id))

    except (ValueError, Http404):

        messages.error(request, "The selected resume was not found.")

        return redirect("resumes:architect_summary_hub")



    # Check whether there is enough information to create a summary.

    candidate_information = [

        resume.full_name,

        resume.target_role,

        resume.education,

        resume.experience,

        resume.skills,

        resume.projects,

        resume.certifications,

    ]



    if not any(value and value.strip() for value in candidate_information):

        messages.error(

            request,

            "Your resume is empty. Add your education, skills, "

            "experience or projects before generating a summary."

        )

        return redirect("resumes:architect_summary_hub")



    try:

        generated_summary = generate_builder_summary(resume)



        resume.professional_summary = generated_summary

        resume.status = "completed"

        resume.save(

            update_fields=[

                "professional_summary",

                "status",

                "updated_at",

            ]

        )



        messages.success(

            request,

            "Your professional summary was generated using the free local generator. No API credits used!"

        )



        return redirect(

            "resumes:architect_preview",

            pk=resume.pk,

        )



    except Exception as exc:



        # Print the actual error in the VS Code terminal.

        print("\n========== RESUME SUMMARY ERROR ==========")

        print(type(exc).__name__)

        print(str(exc))

        print("==========================================\n")



        # Show the error on the webpage too.

        resumes = BuilderResume.objects.filter(

            user=request.user

        ).order_by("-updated_at")



        return render(

            request,

            "resumes/summary_hub.html",

            {

                "resumes": resumes,

                "error_message": str(exc),

                "selected_resume_id": resume.pk,

            },

            status=502,

        )





# ============================================================

# AI RESUME ARCHITECT: PROJECT DESCRIPTION ENHANCER

# ============================================================



@login_required

def architect_project_enhancer(request):



    resumes = BuilderResume.objects.filter(

        user=request.user

    ).order_by("-updated_at")



    context = {

        "resumes": resumes,

        "improved_text": "",

        "project_description": "",

        "selected_resume_id": "",

        "target_role": "",

    }



    if request.method == "POST":



        action = request.POST.get(

            "action",

            "improve",

        )



        resume_id = request.POST.get(

            "resume_id",

            "",

        ).strip()



        context["selected_resume_id"] = resume_id



        context["target_role"] = request.POST.get(

            "target_role",

            "",

        ).strip()



        # Save improved text to the selected resume.

        if action == "save":



            if not resume_id:



                messages.error(

                    request,

                    "Select a resume before saving.",

                )



                return redirect(

                    "resumes:architect_project_enhancer"

                )



            resume = get_user_resume(

                request,

                resume_id,

            )



            improved = request.POST.get(

                "improved_text",

                "",

            ).strip()



            if not improved:



                messages.error(

                    request,

                    "No improved text to save.",

                )



                return redirect(

                    "resumes:architect_project_enhancer"

                )



            resume.projects = improved

            resume.save()



            messages.success(

                request,

                "Improved project description saved.",

            )



            return redirect(

                "resumes:builder_edit",

                pk=resume.pk,

            )



        # Generate improved project content.

        original = request.POST.get(

            "project_description",

            "",

        ).strip()



        context["project_description"] = original



        if not original:



            messages.error(

                request,

                "Enter your original project description.",

            )



        else:



            role = (

                context["target_role"]

                or "the target role"

            )



            try:



                context["improved_text"] = improve_project_description(original)

            except Exception as exc:



                messages.error(

                    request,

                    f"Project improvement failed: {exc}",

                )



    return render(

        request,

        "resumes/project_enhancer.html",

        context,

    )





# ============================================================

# AI RESUME ARCHITECT: TEMPLATE CHOICES

# ============================================================



TEMPLATE_CHOICES = [

    {

        "id": "modern",

        "name": "Modern Professional",

        "description": "A contemporary design with a purple accent.",

    },

    {

        "id": "classic",

        "name": "Classic ATS",

        "description": "A simple single-column resume layout.",

    },

    {

        "id": "minimal",

        "name": "Minimal Clean",

        "description": "A clean monochrome resume layout.",

    },

]





# ============================================================

# AI RESUME ARCHITECT: SELECT TEMPLATE

# ============================================================



@login_required

def architect_templates(request):



    resumes = BuilderResume.objects.filter(

        user=request.user

    ).order_by("-updated_at")



    if request.method == "POST":



        resume_id = request.POST.get(

            "resume_id",

            "",

        ).strip()



        template_style = request.POST.get(

            "template_style",

            "modern",

        )



        allowed_styles = {

            item["id"]

            for item in TEMPLATE_CHOICES

        }



        if template_style not in allowed_styles:



            messages.error(

                request,

                "Choose a valid resume template.",

            )



            return redirect(

                "resumes:architect_templates"

            )



        if not resume_id:



            messages.error(

                request,

                "Select a resume first.",

            )



            return redirect(

                "resumes:architect_templates"

            )



        resume = get_user_resume(

            request,

            resume_id,

        )



        request.session[

            f"architect_template_{resume.pk}"

        ] = template_style



        messages.success(

            request,

            "Resume template selected successfully.",

        )



        return redirect(

            "resumes:architect_preview",

            pk=resume.pk,

        )



    return render(

        request,

        "resumes/template_gallery.html",

        {

            "resumes": resumes,

            "template_choices": TEMPLATE_CHOICES,

        },

    )





# ============================================================

# AI RESUME ARCHITECT: RESUME LIBRARY

# ============================================================



@login_required

def architect_library(request):



    resumes = BuilderResume.objects.filter(

        user=request.user

    ).order_by("-updated_at")



    return render(

        request,

        "resumes/architect_library.html",

        {"resumes": resumes},

    )





# ============================================================

# AI RESUME ARCHITECT: PREVIEW

# ============================================================



@login_required

def architect_preview(request, pk):



    resume = get_user_resume(

        request,

        pk,

    )



    template_style = request.session.get(

        f"architect_template_{resume.pk}",

        "modern",

    )



    if template_style not in {

        "modern",

        "classic",

        "minimal",

    }:

        template_style = "modern"



    return render(

        request,

        "resumes/architect_preview.html",

        {

            "resume": resume,

            "template_style": template_style,

            "print_mode": False,

        },

    )





# ============================================================

# AI RESUME ARCHITECT: PRINT / SAVE AS PDF

# ============================================================



@login_required

def architect_download(request, pk):



    resume = get_user_resume(

        request,

        pk,

    )



    template_style = request.session.get(

        f"architect_template_{resume.pk}",

        "modern",

    )



    if template_style not in {

        "modern",

        "classic",

        "minimal",

    }:

        template_style = "modern"



    return render(

        request,

        "resumes/architect_preview.html",

        {

            "resume": resume,

            "template_style": template_style,

            "print_mode": True,

        },

    )
ATS_FEATURES = {
    "compatibility": {
        "title": "ATS Compatibility Estimation",
        "description": "Check your resume completeness."
    },
    "keyword-analysis": {
        "title": "Keyword Analysis",
        "description": "Compare your resume with job requirements."
    },
    "missing-sections": {
        "title": "Missing Section Detection",
        "description": "Find incomplete resume sections."
    },
    "formatting-review": {
        "title": "Formatting Review",
        "description": "Review the structure of your resume content."
    },
    "recommendations": {
        "title": "Improvement Recommendations",
        "description": "Get suggestions to improve your resume."
    },
    "ats-report": {
        "title": "ATS Report",
        "description": "View your complete resume analysis."
    }
}

ATS_STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this",
    "are", "you", "your", "will", "have", "has", "our",
    "job", "work", "role", "using", "use", "into", "about"
}


def ats_words(value):
    words = re.findall(
        r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}",
        str(value or "").lower()
    )

    return list(dict.fromkeys(
        word for word in words
        if word not in ATS_STOP_WORDS
    ))


def ats_base_checks(resume):
    checks = [
        ("Contact information",
         bool(resume.email and resume.phone), 10,
         "Add both your email address and phone number."),

        ("Professional summary",
         bool(resume.professional_summary), 15,
         "Add a professional summary."),

        ("Education",
         bool(resume.education), 10,
         "Add your education details."),

        ("Technical skills",
         bool(resume.skills), 15,
         "Add relevant technical skills."),

        ("Experience",
         bool(resume.experience), 15,
         "Add relevant experience or practical training."),

        ("Projects",
         bool(resume.projects), 15,
         "Add relevant projects and explain your contributions."),

        ("Target role",
         bool(resume.target_role), 10,
         "Add your target job role."),

        ("Certifications",
         bool(resume.certifications), 5,
         "Add relevant certifications, if available."),

        ("Professional profile links",
         bool(resume.linkedin or resume.github or resume.portfolio), 5,
         "Consider adding LinkedIn, GitHub or portfolio links.")
    ]

    return checks


def ats_keyword_checks(resume, job_description=""):
    # Use the submitted description when provided; otherwise use the saved one.
    job_text = str(job_description or resume.job_description or "")
    job_words = ats_words(job_text)

    resume_text = " ".join([
        str(resume.professional_summary or ""),
        str(resume.education or ""),
        str(resume.experience or ""),
        str(resume.skills or ""),
        str(resume.projects or ""),
        str(resume.certifications or ""),
        str(resume.target_role or "")
    ])

    resume_words = set(ats_words(resume_text))

    if not job_words:
        return [], [], None

    matched = [word for word in job_words if word in resume_words]
    missing = [word for word in job_words if word not in resume_words]

    score = round(len(matched) / len(job_words) * 100)

    return matched, missing, score


def ats_group(title, rows):
    return {
        "heading": title,
        "items": [
            {
                "label": label,
                "status": status,
                "detail": detail
            }
            for label, status, detail in rows
        ]
    }


def analyze_ats_feature(feature, resume, job_description=""):

    checks = ats_base_checks(resume)

    score = sum(
        points for _, present, points, _ in checks if present
    )

    base_group = ats_group(
        "Resume completeness",
        [
            (
                label,
                present,
                "Section information is available."
                if present else advice
            )
            for label, present, points, advice in checks
        ]
    )

    matched, missing, keyword_score = ats_keyword_checks(
        resume, job_description=job_description
    )

    keyword_group = ats_group(
        "Job-description keyword matching",
        (
            [(
                f"Matched keyword: {word}",
                True,
                "Found in your resume."
            ) for word in matched]
            +
            [(
                f"Missing keyword: {word}",
                False,
                "Consider adding this only if it accurately describes your experience."
            ) for word in missing]
        )
    )

    missing_group = ats_group(
        "Missing sections",
        [
            (
                label,
                present,
                "Section found."
                if present else advice
            )
            for label, present, points, advice in checks
        ]
    )

    summary_words = len(
        (resume.professional_summary or "").split()
    )

    experience = str(resume.experience or "")
    projects = str(resume.projects or "")
    skills = ats_words(resume.skills)

    formatting_rows = [
        (
            "Summary length",
            30 <= summary_words <= 80,
            f"Your summary has {summary_words} words. A concise summary of around 30–80 words is a useful target."
        ),
        (
            "Experience bullet structure",
            not experience or bool(re.search(r"(^|\n)\s*[-•*]", experience)),
            "Use clear bullet points to describe your work."
        ),
        (
            "Project bullet structure",
            not projects or bool(re.search(r"(^|\n)\s*[-•*]", projects)),
            "Use bullet points to explain project features and contributions."
        ),
        (
            "Skills length",
            len(skills) <= 25,
            "Keep your skills section focused on relevant skills."
        )
    ]

    formatting_group = ats_group(
        "Content formatting checks",
        formatting_rows
    )

    recommendations = []

    for label, present, points, advice in checks:
        if not present:
            recommendations.append(
                (label, False, advice)
            )

    for word in missing[:15]:
        recommendations.append((
            f"Job keyword: {word}",
            False,
            "Include this keyword only when it honestly represents your skills or experience."
        ))

    for label, status, detail in formatting_rows:
        if not status:
            recommendations.append(
                (label, False, detail)
            )

    if not recommendations:
        recommendations.append((
            "Resume content",
            True,
            "No major issues were detected by these basic checks."
        ))

    recommendations_group = ats_group(
        "Personalized suggestions",
        recommendations
    )

    results = {
        "compatibility": {
            "title": "ATS Compatibility Estimation",
            "score": score,
            "groups": [base_group]
        },
        "keyword-analysis": {
            "title": "Keyword Analysis",
            "score": keyword_score,
            "groups": [keyword_group]
        },
        "missing-sections": {
            "title": "Missing Section Detection",
            "score": None,
            "groups": [missing_group]
        },
        "formatting-review": {
            "title": "Formatting Review",
            "score": None,
            "groups": [formatting_group]
        },
        "recommendations": {
            "title": "Improvement Recommendations",
            "score": None,
            "groups": [recommendations_group]
        },
        "ats-report": {
            "title": "Complete ATS Report",
            "score": score,
            "groups": [
                base_group,
                keyword_group,
                missing_group,
                formatting_group,
                recommendations_group
            ]
        }
    }

    return results[feature]


@login_required
def ats_feature_action(request, feature):

    if feature not in ATS_FEATURES:
        raise Http404("ATS feature not found.")

    resumes = BuilderResume.objects.filter(
        user=request.user
    ).order_by("-updated_at")

    result = None
    selected_resume_id = ""
    job_description = ""

    if request.method == "POST":
        selected_resume_id = request.POST.get("resume_id", "").strip()
        job_description = request.POST.get("job_description", "").strip()

        resume = get_object_or_404(
            BuilderResume,
            pk=selected_resume_id,
            user=request.user
        )

        result = analyze_ats_feature(
            feature,
            resume,
            job_description=job_description,
        )

    return render(
        request,
        "resumes/ats_feature_detail.html",
        {
            "feature": ATS_FEATURES[feature],
            "resumes": resumes,
            "result": result,
            "has_score": bool(
                result is not None and result["score"] is not None
            ),
            "selected_resume_id": selected_resume_id,
            "job_description": job_description,
        }
    )

# ============================================================
# JOB MATCH AI - SIX FUNCTIONAL FEATURES
# Free local keyword-based analysis
# ============================================================

JOB_MATCH_FEATURES = {
    "paste-description": {
        "title": "Paste Job Description",
        "description": "Enter and inspect the requirements of your target job."
    },
    "skill-comparison": {
        "title": "Compare Your Skills",
        "description": "Compare your saved resume skills with job requirements."
    },
    "missing-keywords": {
        "title": "Find Missing Keywords",
        "description": "Identify job-description terms not found in your resume."
    },
    "experience-analysis": {
        "title": "Analyze Experience",
        "description": "Check how your recorded experience relates to the target job."
    },
    "recommendations": {
        "title": "Get Recommendations",
        "description": "Receive practical suggestions based on your resume and target job."
    },
    "create-version": {
        "title": "Create Job-Specific Resume Version",
        "description": "Create a separate editable resume draft for this job."
    },
}

JOB_MATCH_STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this",
    "are", "you", "your", "will", "have", "has", "our",
    "job", "work", "role", "using", "use", "into", "about",
    "who", "what", "when", "where", "why", "how",
    "is", "a", "an", "to", "in", "of", "on", "as",
    "or", "at", "by", "be", "we", "it", "their",
    "they", "them", "these", "those", "which", "such",
    "all", "any", "can", "may", "must", "should",
    "will", "would", "could", "able", "also", "more",
    "years", "year", "experience", "looking", "seeking",
    "candidate", "responsibilities", "requirements",
    "required", "preferred", "including", "ability"
}


def job_match_words(value):
    """Extract unique, useful words from supplied text."""

    words = re.findall(
        r"[a-z][a-z0-9+#.-]*",
        str(value or "").lower()
    )

    return list(dict.fromkeys(
        word for word in words
        if len(word) >= 2 and word not in JOB_MATCH_STOP_WORDS
    ))


def job_match_group(title, rows):
    """Format a group of Job Match results for the template."""

    return {
        "heading": title,
        "items": [
            {
                "label": label,
                "status": status,
                "detail": detail,
            }
            for label, status, detail in rows
        ]
    }


def analyze_job_match_feature(feature, resume, job_description):
    """Build an independent result for each Job Match feature."""

    job_words = job_match_words(job_description)
    job_word_set = set(job_words)

    resume_text = " ".join([
        str(resume.professional_summary or ""),
        str(resume.education or ""),
        str(resume.experience or ""),
        str(resume.skills or ""),
        str(resume.projects or ""),
        str(resume.certifications or ""),
        str(resume.target_role or ""),
    ])

    resume_words = set(job_match_words(resume_text))
    skill_words = set(job_match_words(resume.skills))
    experience_words = set(job_match_words(resume.experience))

    matched_resume = sorted(job_word_set & resume_words)
    missing_resume = sorted(job_word_set - resume_words)

    matched_skills = sorted(job_word_set & skill_words)
    missing_skills = sorted(job_word_set - skill_words)

    matched_experience = sorted(job_word_set & experience_words)
    missing_experience = sorted(job_word_set - experience_words)

    overall_score = (
        round(len(matched_resume) / len(job_word_set) * 100)
        if job_word_set else 0
    )

    skill_score = (
        round(len(matched_skills) / len(job_word_set) * 100)
        if job_word_set else 0
    )

    experience_score = (
        round(len(matched_experience) / len(job_word_set) * 100)
        if job_word_set else 0
    )

    # --------------------------------------------------------
    # FEATURE 1: PASTE JOB DESCRIPTION
    # --------------------------------------------------------

    if feature == "paste-description":

        overview_group = job_match_group(
            "Job description overview",
            [
                (
                    "Job description received",
                    bool(job_description.strip()),
                    f"{len(job_description)} characters entered."
                ),
                (
                    "Requirements identified",
                    bool(job_words),
                    f"{len(job_words)} distinct keywords and terms extracted."
                ),
                (
                    "Resume selected",
                    True,
                    f"Analysis is using {resume.title or resume.full_name}'s saved resume."
                ),
            ]
        )

        keyword_group = job_match_group(
            "Extracted job terms",
            [
                (
                    word,
                    True,
                    "Identified in the supplied job description."
                )
                for word in job_words[:50]
            ]
        )

        return {
            "title": "Job Description Analysis",
            "score": None,
            "groups": [overview_group, keyword_group],
        }

    # --------------------------------------------------------
    # FEATURE 2: COMPARE YOUR SKILLS
    # --------------------------------------------------------

    if feature == "skill-comparison":

        matched_group = job_match_group(
            "Skills and terms found in your skills section",
            [
                (
                    word,
                    True,
                    "Found in your saved skills information."
                )
                for word in matched_skills
            ]
        )

        missing_group = job_match_group(
            "Potential skills to review",
            [
                (
                    word,
                    False,
                    "Not found in your saved skills section. Add it only if you genuinely have this skill."
                )
                for word in missing_skills[:30]
            ]
        )

        return {
            "title": "Your Skill Comparison",
            "score": skill_score,
            "groups": [matched_group, missing_group],
        }

    # --------------------------------------------------------
    # FEATURE 3: FIND MISSING KEYWORDS
    # --------------------------------------------------------

    if feature == "missing-keywords":

        matched_group = job_match_group(
            "Keywords found in your resume",
            [
                (
                    word,
                    True,
                    "This term appears in your resume."
                )
                for word in matched_resume
            ]
        )

        missing_group = job_match_group(
            "Potentially missing keywords",
            [
                (
                    word,
                    False,
                    "Not found in your resume text. Include it only when it accurately describes your qualifications."
                )
                for word in missing_resume[:40]
            ]
        )

        return {
            "title": "Missing Keyword Analysis",
            "score": overall_score,
            "groups": [matched_group, missing_group],
        }

    # --------------------------------------------------------
    # FEATURE 4: ANALYZE EXPERIENCE
    # --------------------------------------------------------

    if feature == "experience-analysis":

        experience_group = job_match_group(
            "Job terms found in your experience",
            [
                (
                    word,
                    True,
                    "This term appears in your saved experience section."
                )
                for word in matched_experience
            ]
        )

        missing_group = job_match_group(
            "Job terms not found in experience",
            [
                (
                    word,
                    False,
                    "Not found in your experience text. Add supporting details only when they reflect your actual work."
                )
                for word in missing_experience[:30]
            ]
        )

        return {
            "title": "Experience Analysis",
            "score": experience_score,
            "groups": [experience_group, missing_group],
        }

    # --------------------------------------------------------
    # FEATURE 5: GET RECOMMENDATIONS
    # --------------------------------------------------------

    if feature == "recommendations":

        recommendations = []

        if not resume.professional_summary:
            recommendations.append((
                "Professional summary",
                False,
                "Add a short professional summary aligned with your target job."
            ))

        if not resume.skills:
            recommendations.append((
                "Skills section",
                False,
                "Add relevant technical and professional skills."
            ))

        if not resume.experience:
            recommendations.append((
                "Experience section",
                False,
                "Include relevant work, internship, training or practical experience."
            ))

        if not resume.projects:
            recommendations.append((
                "Projects section",
                False,
                "Add projects that demonstrate skills relevant to this job."
            ))

        if not matched_skills:
            recommendations.append((
                "Skill alignment",
                False,
                "Review the job requirements and compare them with your actual skills."
            ))

        for word in missing_resume[:12]:
            recommendations.append((
                f"Review keyword: {word}",
                False,
                "This job-description term is not found in your resume. Include it only if accurate."
            ))

        if not recommendations:
            recommendations.append((
                "Resume review",
                True,
                "No major content gaps were identified by these basic keyword checks."
            ))

        recommendation_group = job_match_group(
            "Personalized recommendations",
            recommendations
        )

        return {
            "title": "Job Match Recommendations",
            "score": overall_score,
            "groups": [recommendation_group],
        }

    raise Http404("Job Match feature not found.")


# ============================================================
# JOB MATCH AI - FEATURE ACTION VIEW
# ============================================================

@login_required
def job_match_feature_action(request, feature):

    if feature not in JOB_MATCH_FEATURES:
        raise Http404("Job Match feature not found.")

    resumes = BuilderResume.objects.filter(
        user=request.user
    ).order_by("-updated_at")

    result = None
    selected_resume_id = ""
    job_description = ""

    if request.method == "POST":

        selected_resume_id = request.POST.get(
            "resume_id", ""
        ).strip()

        job_description = request.POST.get(
            "job_description", ""
        ).strip()

        if not selected_resume_id:
            messages.error(
                request,
                "Please select a saved resume."
            )

        elif not job_description:
            messages.error(
                request,
                "Please paste the target job description."
            )

        elif len(job_description) > 20000:
            messages.error(
                request,
                "Please keep the job description under 20,000 characters."
            )

        else:
            # Only allow the logged-in user to access their resume.
            resume = get_object_or_404(
                BuilderResume,
                pk=selected_resume_id,
                user=request.user
            )

            # ------------------------------------------------
            # FEATURE 6: CREATE JOB-SPECIFIC RESUME VERSION
            # ------------------------------------------------

            if feature == "create-version":

                original_title = (
                    resume.title or resume.full_name or "Resume"
                )

                role = (
                    resume.target_role or "Job Match"
                )

                new_title = (
                    f"{original_title[:60]} - {role[:50]} Version"
                )[:150]

                job_version = BuilderResume.objects.create(
                    user=request.user,
                    title=new_title,
                    career_level=resume.career_level,
                    full_name=resume.full_name,
                    email=resume.email,
                    phone=resume.phone,
                    location=resume.location,
                    linkedin=resume.linkedin,
                    portfolio=resume.portfolio,
                    github=resume.github,
                    target_role=resume.target_role,
                    professional_summary=resume.professional_summary,
                    education=resume.education,
                    experience=resume.experience,
                    skills=resume.skills,
                    projects=resume.projects,
                    certifications=resume.certifications,
                    job_description=job_description,
                    status="draft",
                )

                messages.success(
                    request,
                    "A separate job-specific resume draft was created. "
                    "Your original resume remains unchanged."
                )

                return redirect(
                    "resumes:builder_edit",
                    pk=job_version.pk
                )

            # ------------------------------------------------
            # FEATURES 1 TO 5
            # ------------------------------------------------

            result = analyze_job_match_feature(
                feature,
                resume,
                job_description
            )

    return render(
        request,
        "resumes/job_match_feature_detail.html",
        {
            "feature": JOB_MATCH_FEATURES[feature],
            "resumes": resumes,
            "result": result,
            "has_score": (
                result is not None
                and result.get("score") is not None
            ),
            "selected_resume_id": str(selected_resume_id),
            "job_description": job_description,
        }
    )

# ============================================================
# SMART SKILL ENHANCER - SIX FUNCTIONAL FEATURES
# Free local text processing; no paid API or external service.
# ============================================================

SKILL_ENHANCER_FEATURES = {
    "rewrite-project": {
        "title": "Rewrite Project Descriptions",
        "description": "Organize project details into clear, professional bullet points.",
        "input_label": "Enter your project description",
        "placeholder": "Describe your project, technologies and contributions...",
    },
    "improve-grammar": {
        "title": "Improve Grammar",
        "description": "Clean up spacing, capitalization and selected common spelling mistakes.",
        "input_label": "Enter text to improve",
        "placeholder": "Paste your resume text here...",
    },
    "suggest-technical-skills": {
        "title": "Suggest Technical Skills",
        "description": "Find technical skill ideas related to your target role and supplied content.",
        "input_label": "Enter your target role or job description",
        "placeholder": "Example: Python and Django developer with SQL and REST API experience...",
    },
    "achievement-statements": {
        "title": "Generate Achievement Statements",
        "description": "Format supplied responsibilities as concise, action-led resume statements.",
        "input_label": "Enter your experience or project details",
        "placeholder": "Describe what you worked on and what you contributed...",
    },
    "improve-action-verbs": {
        "title": "Improve Action Verbs",
        "description": "Replace selected weak sentence openings with stronger professional verbs.",
        "input_label": "Enter your resume bullet points",
        "placeholder": "Example: Worked on a Django project...",
    },
    "compare-content": {
        "title": "Compare Original and Improved Content",
        "description": "View your original text alongside a cleaned-up version.",
        "input_label": "Enter your original resume content",
        "placeholder": "Paste your original project or experience description...",
    },
}


SKILL_ENHANCER_SPELLING = {
    "teh": "the",
    "recieve": "receive",
    "seperate": "separate",
    "developement": "development",
    "experiance": "experience",
    "managment": "management",
    "responsiblities": "responsibilities",
    "enviroment": "environment",
    "acheivement": "achievement",
    "acheivements": "achievements",
    "proffesional": "professional",
    "buisness": "business",
    "occurence": "occurrence",
    "begining": "beginning",
    " sucess": " success",
}


def skill_enhancer_split_text(value):
    """Split supplied content into non-empty lines or sentences."""
    value = str(value or "").strip()
    if not value:
        return []

    lines = [line.strip() for line in value.splitlines() if line.strip()]
    if len(lines) == 1:
        lines = re.split(r"(?<=[.!?])\s+", lines[0])

    items = []
    for line in lines:
        line = re.sub(r"^\s*(?:[-*•]+|\d+[.)])\s*", "", line).strip()
        line = re.sub(r"\s+", " ", line)
        if line:
            items.append(line)
    return items


def skill_enhancer_clean_sentence(value):
    """Apply conservative local cleanup; this is not full AI proofreading."""
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"([,;:!?])(?=\S)", r"\1 ", text)

    for wrong, correct in SKILL_ENHANCER_SPELLING.items():
        if wrong.startswith(" "):
            text = text.replace(wrong, correct)
        else:
            text = re.sub(
                rf"\b{re.escape(wrong)}\b",
                correct,
                text,
                flags=re.IGNORECASE,
            )

    text = re.sub(
        r"\b(\w+)(\s+\1\b)+",
        r"\1",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\bi\b", "I", text)

    if text:
        text = text[0].upper() + text[1:]
        if text[-1] not in ".!?":
            text += "."
    return text


def skill_enhancer_grammar_text(value):
    """Clean each supplied line while retaining the line structure."""
    lines = [line.strip() for line in str(value or "").splitlines() if line.strip()]
    cleaned = []
    for line in lines:
        line = re.sub(r"^\s*(?:[-*•]+|\d+[.)])\s*", "", line)
        cleaned.append(skill_enhancer_clean_sentence(line))
    return "\n".join(cleaned)


def skill_enhancer_action_verb(value):
    """Strengthen selected opening phrases without adding new claims."""
    text = skill_enhancer_clean_sentence(value)
    replacements = [
        ("was responsible for", "Managed"),
        ("participated in", "Contributed to"),
        ("collaborated on", "Contributed to"),
        ("worked with", "Collaborated with"),
        ("worked on", "Developed"),
        ("helped with", "Supported"),
        ("looked after", "Maintained"),
        ("handled", "Managed"),
        ("helped", "Supported"),
        ("used", "Applied"),
        ("made", "Created"),
        ("did", "Executed"),
    ]
    for weak, strong in replacements:
        if re.match(rf"^{re.escape(weak)}\b", text, flags=re.IGNORECASE):
            text = re.sub(
                rf"^{re.escape(weak)}\b",
                strong,
                text,
                count=1,
                flags=re.IGNORECASE,
            )
            break
    return text


def skill_enhancer_rewrite_project(value):
    """Format project details into readable bullets without inventing facts."""
    items = skill_enhancer_split_text(value)
    if not items:
        raise ValueError("Enter a project description first.")
    return "\n".join(
        f"• {skill_enhancer_clean_sentence(item)}" for item in items
    )


def skill_enhancer_make_achievements(value):
    """Create action-led statements from user-provided responsibilities."""
    items = skill_enhancer_split_text(value)
    if not items:
        raise ValueError("Enter your experience or project details first.")
    return "\n".join(
        f"• {skill_enhancer_action_verb(item)}" for item in items
    )


def skill_enhancer_improve_verbs(value):
    """Improve selected weak opening verbs in supplied bullet points."""
    items = skill_enhancer_split_text(value)
    if not items:
        raise ValueError("Enter your resume statements first.")
    return "\n".join(
        f"• {skill_enhancer_action_verb(item)}" for item in items
    )


def skill_enhancer_suggest_skills(value, resume):
    """Suggest catalogue skills based on context; suggestions are not credentials."""
    context = " ".join([
        str(value or ""),
        str(resume.target_role or ""),
        str(resume.job_description or ""),
        str(resume.projects or ""),
        str(resume.experience or ""),
        str(resume.skills or ""),
    ]).casefold()

    catalogue = {
        "python": ["Pandas", "NumPy", "Python scripting", "Unit testing"],
        "django": ["Django REST Framework", "Django ORM", "Authentication", "API integration"],
        "flask": ["Flask", "REST API development", "API testing"],
        "sql": ["SQL joins", "Database design", "Query optimization", "Database indexing"],
        "mysql": ["MySQL", "Database design", "Query optimization"],
        "machine learning": ["Scikit-learn", "Feature engineering", "Model evaluation", "Data preprocessing"],
        "artificial intelligence": ["Machine learning", "Model evaluation", "AI application development"],
        "generative ai": ["Prompt engineering", "LLM integration", "Retrieval-Augmented Generation", "Embeddings"],
        "llm": ["Prompt engineering", "LLM integration", "Embeddings", "Vector databases"],
        "html": ["HTML5", "Semantic HTML", "Responsive web design"],
        "css": ["CSS3", "Responsive design", "Flexbox", "CSS Grid"],
        "javascript": ["JavaScript", "DOM manipulation", "Frontend validation"],
        "react": ["React", "Component development", "State management"],
        "git": ["Git", "GitHub", "Branch management", "Version control"],
        "docker": ["Docker", "Containerization", "Docker Compose"],
        "api": ["REST API integration", "API testing", "JSON handling"],
    }

    existing = {
        item.strip().casefold()
        for item in re.split(r"[,;\n|•]+", str(resume.skills or ""))
        if item.strip()
    }

    suggestions = []
    for trigger, candidates in catalogue.items():
        if trigger in context:
            for candidate in candidates:
                if candidate.casefold() not in existing and candidate not in suggestions:
                    suggestions.append(candidate)

    return suggestions[:25]


def skill_enhancer_process(feature, source_text, resume):
    """Run the selected local Smart Skill Enhancer operation."""
    if feature == "rewrite-project":
        improved = skill_enhancer_rewrite_project(source_text)
    elif feature == "improve-grammar":
        improved = skill_enhancer_grammar_text(source_text)
    elif feature == "suggest-technical-skills":
        suggestions = skill_enhancer_suggest_skills(source_text, resume)
        improved = "\n".join(f"• {item}" for item in suggestions)
        if not improved:
            improved = "No catalogue suggestions matched. Add more detail about your target role or job description."
        return {
            "original_text": source_text,
            "improved_text": improved,
            "suggestions": suggestions,
            "comparison": False,
        }
    elif feature == "achievement-statements":
        improved = skill_enhancer_make_achievements(source_text)
    elif feature == "improve-action-verbs":
        improved = skill_enhancer_improve_verbs(source_text)
    elif feature == "compare-content":
        improved = skill_enhancer_grammar_text(source_text)
    else:
        raise Http404("Smart Skill Enhancer feature not found.")

    return {
        "original_text": source_text,
        "improved_text": improved,
        "suggestions": [],
        "comparison": feature == "compare-content",
    }


# ============================================================
# SMART SKILL ENHANCER - FEATURE ACTION VIEW
# ============================================================

@login_required
def skill_enhancer_feature_action(request, feature):
    if feature not in SKILL_ENHANCER_FEATURES:
        raise Http404("Smart Skill Enhancer feature not found.")

    resumes = BuilderResume.objects.filter(
        user=request.user
    ).order_by("-updated_at")

    result = None
    selected_resume_id = ""
    source_text = ""
    save_allowed = feature != "suggest-technical-skills"

    default_fields = {
        "rewrite-project": "projects",
        "improve-grammar": "projects",
        "suggest-technical-skills": "job_description",
        "achievement-statements": "experience",
        "improve-action-verbs": "experience",
        "compare-content": "projects",
    }

    if request.method == "POST":
        selected_resume_id = request.POST.get("resume_id", "").strip()
        action = request.POST.get("action", "process").strip()

        if not selected_resume_id:
            messages.error(request, "Please select a saved resume.")
        else:
            resume = get_object_or_404(
                BuilderResume,
                pk=selected_resume_id,
                user=request.user,
            )

            if action == "save":
                if not save_allowed:
                    messages.error(
                        request,
                        "Technical skill suggestions are for review only. Add skills to your resume only if you genuinely possess them.",
                    )
                else:
                    improved_text = request.POST.get("improved_text", "").strip()
                    save_to = request.POST.get("save_to", "").strip()
                    allowed_fields = {
                        "projects",
                        "experience",
                        "professional_summary",
                    }

                    if save_to not in allowed_fields:
                        messages.error(request, "Choose a valid resume section to update.")
                    elif not improved_text:
                        messages.error(request, "There is no improved content to save.")
                    elif len(improved_text) > 15000:
                        messages.error(request, "The improved content is too long to save.")
                    else:
                        setattr(resume, save_to, improved_text)
                        resume.save(update_fields=[save_to, "updated_at"])
                        messages.success(
                            request,
                            "Improved content saved to your selected resume section.",
                        )
                        return redirect("resumes:builder_edit", pk=resume.pk)

            source_text = request.POST.get("source_text", "").strip()
            if not source_text:
                source_text = str(getattr(resume, default_fields[feature], "") or "").strip()
            if feature == "suggest-technical-skills" and not source_text:
                source_text = str(resume.target_role or "").strip()

            if len(source_text) > 15000:
                messages.error(request, "Please keep the input under 15,000 characters.")
            elif not source_text:
                messages.error(request, "Please enter the content you want to process.")
            elif action != "save":
                try:
                    result = skill_enhancer_process(feature, source_text, resume)
                except ValueError as exc:
                    messages.error(request, str(exc))

    return render(
        request,
        "resumes/skill_enhancer_detail.html",
        {
            "feature": SKILL_ENHANCER_FEATURES[feature],
            "resumes": resumes,
            "result": result,
            "selected_resume_id": str(selected_resume_id),
            "source_text": source_text,
            "save_allowed": save_allowed,
            "feature_slug": feature,
        },
    )



# ============================================================
# INTERVIEW COACH ROUTE INTEGRATION
# Keep the existing resumes:interview_coach_feature_action URL name.
# ============================================================
interview_coach_feature_action = agent_interview_coach_feature_action
