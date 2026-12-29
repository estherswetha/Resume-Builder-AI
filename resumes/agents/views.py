"""Django views connecting the local interview agents to ResumeGen.AI."""

from statistics import mean

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from ..models import BuilderResume, InterviewPractice
from .engine import (
    InterviewOrchestratorAgent,
    ProgressCoachAgent,
    ollama_status,
)

INTERVIEW_FEATURES = {
    "technical-questions": {
        "title": "Technical Questions",
        "description": "Practice Python, Django, SQL, APIs and questions based on your saved resume.",
        "kind": "technical",
    },
    "hr-questions": {
        "title": "HR Questions",
        "description": "Practice introductions, strengths, career goals and workplace questions.",
        "kind": "hr",
    },
    "behavioral-questions": {
        "title": "Behavioral Questions",
        "description": "Practice scenario questions and structure answers with the STAR method.",
        "kind": "behavioral",
    },
    "voice-text-practice": {
        "title": "Voice and Text Practice",
        "description": "Run a mixed mock interview using text, speech playback and browser voice input where supported.",
        "kind": "mixed",
    },
    "answer-feedback": {
        "title": "Answer Feedback",
        "description": "Submit your own interview question and answer for a structured review.",
        "kind": "custom",
    },
    "interview-history": {
        "title": "Interview History",
        "description": "Review previous answers, feedback and your practice progress.",
        "kind": "history",
    },
}

AGENT_NAMES = [
    "Resume Analyst Agent",
    "Interviewer Agent",
    "Answer Evaluator Agent",
    "STAR Coach Agent",
    "Follow-up Agent",
    "Progress Coach Agent",
]


def _session_key(user_id, feature):
    return f"resume_interview_{user_id}_{feature}"


@login_required
def interview_coach_home(request):
    resumes = BuilderResume.objects.filter(user=request.user).order_by("-updated_at")
    progress = ProgressCoachAgent.summary(request.user)
    return render(request, "resumes/interview_coach.html", {
        "features": INTERVIEW_FEATURES,
        "resumes": resumes[:5],
        "total_resumes": resumes.count(),
        "progress": progress,
        "agent_names": AGENT_NAMES,
        "ollama_status": ollama_status(),
    })


@login_required
def interview_coach_feature_action(request, feature):
    config = INTERVIEW_FEATURES.get(feature)
    if not config:
        raise Http404("Interview Coach feature not found.")

    progress = ProgressCoachAgent.summary(request.user)

    if feature == "interview-history":
        history = InterviewPractice.objects.filter(
            user=request.user
        ).select_related("resume").order_by("-created_at")[:100]
        return render(request, "resumes/interview_coach_detail.html", {
            "feature": config,
            "feature_slug": feature,
            "is_history": True,
            "history": history,
            "progress": progress,
            "ollama_status": ollama_status(),
        })

    resumes = BuilderResume.objects.filter(user=request.user).order_by("-updated_at")
    key = _session_key(request.user.pk, feature)

    if request.method == "POST":
        action = request.POST.get("action", "").strip()

        if action == "start":
            resume_id = request.POST.get("resume_id", "").strip()
            if not resume_id:
                messages.error(request, "Select one of your saved resumes.")
                return redirect("resumes:interview_coach_feature_action", feature=feature)

            resume = get_object_or_404(BuilderResume, pk=resume_id, user=request.user)
            difficulty = request.POST.get("difficulty", "intermediate")
            if difficulty not in {"beginner", "intermediate", "advanced"}:
                difficulty = "intermediate"

            try:
                question_count = int(request.POST.get("question_count", "5"))
            except (TypeError, ValueError):
                question_count = 5
            if question_count not in {5, 10, 15}:
                question_count = 5

            try:
                state = InterviewOrchestratorAgent.start_session(
                    resume=resume,
                    category=config["kind"],
                    difficulty=difficulty,
                    question_count=question_count,
                    custom_question=request.POST.get("custom_question", ""),
                )
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect("resumes:interview_coach_feature_action", feature=feature)

            state["feature"] = feature
            request.session[key] = state
            request.session.modified = True
            messages.success(request, "Your mock interview session has started.")
            return redirect("resumes:interview_coach_feature_action", feature=feature)

        if action == "reset":
            request.session.pop(key, None)
            messages.info(request, "Your practice session was reset. Your saved history remains available.")
            return redirect("resumes:interview_coach_feature_action", feature=feature)

        if action == "submit":
            state = request.session.get(key)
            if not state:
                messages.error(request, "Start a practice session before submitting an answer.")
                return redirect("resumes:interview_coach_feature_action", feature=feature)
            if state.get("completed"):
                return redirect("resumes:interview_coach_feature_action", feature=feature)

            resume = get_object_or_404(
                BuilderResume,
                pk=state.get("resume_id"),
                user=request.user,
            )
            answer = request.POST.get("answer", "").strip()
            if not answer:
                messages.error(request, "Type or dictate your answer before submitting.")
                return redirect("resumes:interview_coach_feature_action", feature=feature)
            if len(answer) > 12000:
                messages.error(request, "Keep your answer under 12,000 characters.")
                return redirect("resumes:interview_coach_feature_action", feature=feature)

            questions = state.get("questions", [])
            index = state.get("index", 0)
            if index < 0 or index >= len(questions):
                state["completed"] = True
                request.session[key] = state
                request.session.modified = True
                return redirect("resumes:interview_coach_feature_action", feature=feature)

            current = questions[index]
            category = config["kind"]
            evaluation = InterviewOrchestratorAgent.evaluate_answer(
                current["text"], answer, resume, category
            )

            mode_label = "Local Ollama LLM" if evaluation.get("ai_generated") else "Offline rubric agents"
            feedback_text = (
                f"Coaching mode: {mode_label}\n\n"
                + "Strengths:\n- " + "\n- ".join(evaluation["strengths"])
                + "\n\nImprovements:\n- " + "\n- ".join(evaluation["improvements"])
            )
            if evaluation["star_check"]:
                feedback_text += "\n\nSTAR review:\n" + "\n".join(
                    f"{item['label']}: {'Present' if item['present'] else 'Needs detail'}"
                    for item in evaluation["star_check"]
                )

            record = InterviewPractice.objects.create(
                user=request.user,
                resume=resume,
                category=feature,
                question=current["text"],
                answer=answer,
                score=evaluation["score"],
                feedback=feedback_text,
            )

            attempt = {
                "record_id": record.pk,
                "question": current["text"],
                "score": evaluation["score"],
                "word_count": evaluation["word_count"],
                "kind": current.get("kind", "primary"),
            }
            state.setdefault("attempts", []).append(attempt)
            state["last_result"] = {
                "record_id": record.pk,
                "question": current["text"],
                "answer": answer,
                "score": evaluation["score"],
                "word_count": evaluation["word_count"],
                "dimensions": evaluation["dimensions"],
                "strengths": evaluation["strengths"],
                "improvements": evaluation["improvements"],
                "star_check": evaluation["star_check"],
                "is_followup": current.get("kind") == "followup",
                "ai_generated": evaluation.get("ai_generated", False),
            }

            # One follow-up is inserted after each main question, except a custom one-question review.
            if current.get("kind") == "primary" and config["kind"] != "custom":
                state["questions"].insert(
                    index + 1,
                    {"text": evaluation["follow_up"], "kind": "followup"},
                )

            state["index"] = index + 1
            if state["index"] >= len(state["questions"]):
                state["completed"] = True
                attempt_scores = [item["score"] for item in state.get("attempts", [])]
                state["final_average"] = round(mean(attempt_scores)) if attempt_scores else 0

            request.session[key] = state
            request.session.modified = True
            messages.success(request, "Answer saved. The interview agents reviewed your response.")
            return redirect("resumes:interview_coach_feature_action", feature=feature)

    state = request.session.get(key)
    resume = None
    current_question = None
    result = None
    progress_percent = 0

    if state:
        resume = get_object_or_404(BuilderResume, pk=state.get("resume_id"), user=request.user)
        questions = state.get("questions", [])
        index = state.get("index", 0)
        if not state.get("completed") and 0 <= index < len(questions):
            current_question = questions[index]
        result = state.get("last_result")
        if questions:
            progress_percent = min(100, round(index / len(questions) * 100))
        if state.get("completed"):
            progress_percent = 100

    return render(request, "resumes/interview_coach_detail.html", {
        "feature": config,
        "feature_slug": feature,
        "resumes": resumes,
        "state": state,
        "resume": resume,
        "current_question": current_question,
        "result": result,
        "progress": progress,
        "progress_percent": progress_percent,
        "is_history": False,
        "ollama_status": ollama_status(),
        "difficulty_choices": [
            ("beginner", "Beginner"),
            ("intermediate", "Intermediate"),
            ("advanced", "Advanced"),
        ],
    })
