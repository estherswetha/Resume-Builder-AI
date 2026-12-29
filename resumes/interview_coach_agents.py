"""Local multi-agent interview practice for ResumeGen.AI.

These are deterministic, role-based agents. They do not call an LLM or paid API.
They use the existing BuilderResume and InterviewPractice models.
"""

import random
import re
from statistics import mean

from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages

from .models import BuilderResume, InterviewPractice


INTERVIEW_FEATURES = {
    "technical-questions": {
        "title": "Technical Interview",
        "description": "Practice technical questions based on your target role and resume skills.",
        "kind": "technical",
    },
    "hr-questions": {
        "title": "HR Interview",
        "description": "Practice introductions, motivation, strengths and workplace questions.",
        "kind": "hr",
    },
    "behavioral-questions": {
        "title": "Behavioral Interview",
        "description": "Practice scenario questions and structure answers with the STAR method.",
        "kind": "behavioral",
    },
    "voice-text-practice": {
        "title": "Voice and Text Practice",
        "description": "Run a mixed mock interview using text, speech playback and browser voice input when supported.",
        "kind": "mixed",
    },
    "answer-feedback": {
        "title": "Answer Feedback Lab",
        "description": "Submit your own question and answer for a structured practice review.",
        "kind": "feedback",
    },
    "interview-history": {
        "title": "Interview History and Progress",
        "description": "Review past answers, feedback and your recent practice trend.",
        "kind": "history",
    },
}

QUESTION_BANK = {
    "technical": [
        "Explain the difference between a list and a tuple in Python.",
        "How do Python dictionaries work, and when would you use one?",
        "Explain exception handling and give an example from a project.",
        "What is the difference between a Python iterator and a generator?",
        "Explain Django's request-response lifecycle.",
        "What is Django ORM, and why is it useful?",
        "How would you design a Django model for users and their resumes?",
        "What is the difference between authentication and authorization?",
        "How do GET, POST, PUT and DELETE differ in a REST API?",
        "How would you validate and secure data submitted through a Django form?",
        "Explain SQL INNER JOIN and LEFT JOIN with a practical example.",
        "How would you find duplicate records in a SQL table?",
        "What is an index in a database, and what trade-offs does it introduce?",
        "How do you debug a slow database query?",
        "Explain the difference between HTML, CSS and JavaScript.",
        "How would you make a web page responsive on mobile devices?",
        "What is Git branching, and how do you resolve a merge conflict?",
        "How would you test a Django view that requires a logged-in user?",
        "Explain how you would design a file-upload feature safely.",
        "Describe the architecture of a project you built and explain the data flow.",
        "What is an API, and how does your application consume one?",
        "How would you protect secrets such as API keys in a Django project?",
        "What is the difference between a process and a thread?",
        "How would you improve the performance of a Python application?",
    ],
    "hr": [
        "Tell me about yourself and the kind of role you are seeking.",
        "Why are you interested in this role and this organization?",
        "What are your strongest professional or technical qualities?",
        "What is one skill you are actively improving?",
        "Why should we consider you for this position?",
        "Describe a project you are proud of and your contribution to it.",
        "How do you respond when you receive constructive feedback?",
        "What kind of team environment helps you do your best work?",
        "How do you organize your work when several tasks are due at once?",
        "What are your short-term learning and career goals?",
        "What would you like to learn in your first three months in this role?",
        "What questions would you ask the interviewer before accepting an offer?",
    ],
    "behavioral": [
        "Describe a difficult problem you faced and how you solved it.",
        "Tell me about a time you had to learn a new technology quickly.",
        "Describe a time you worked with someone who had a different approach.",
        "Tell me about a mistake you made and what you changed afterward.",
        "Describe a time you took initiative without being asked.",
        "Tell me about a deadline you had to manage under pressure.",
        "Describe a time you received feedback and applied it.",
        "Give an example of how you helped a team reach a goal.",
        "Tell me about a time a project did not go as planned.",
        "Describe a decision you made after comparing multiple options.",
        "Tell me about a time you had to explain a technical idea to a non-technical person.",
        "Describe a time you improved a process or made a task more efficient.",
    ],
}


class ResumeAnalystAgent:
    """Extract role, skills and project context from the user's saved resume."""

    @staticmethod
    def analyze(resume):
        skills = [
            item.strip()
            for item in re.split(r"[,;\n|•]+", str(resume.skills or ""))
            if item.strip()
        ]
        projects = [
            item.strip()
            for item in re.split(r"[\n•]+", str(resume.projects or ""))
            if item.strip()
        ]
        return {
            "name": resume.full_name,
            "role": resume.target_role or "your target role",
            "skills": skills[:12],
            "projects": projects[:4],
            "experience_available": bool((resume.experience or "").strip()),
        }


class InterviewerAgent:
    """Build a randomized question set from a role-specific local question bank."""

    @staticmethod
    def build_questions(category, profile, difficulty="intermediate", count=5):
        if category == "mixed":
            pool = QUESTION_BANK["technical"] + QUESTION_BANK["hr"] + QUESTION_BANK["behavioral"]
        else:
            pool = list(QUESTION_BANK.get(category, []))

        role = profile.get("role", "your target role")
        for skill in profile.get("skills", [])[:8]:
            pool.append(f"Explain a practical use of {skill} and describe a problem it can help solve.")
            pool.append(f"What are the strengths, limitations and common use cases of {skill}?")

        if profile.get("projects"):
            pool.append("Choose one project from your resume. Explain its architecture, your contribution and one challenge you addressed.")
        if profile.get("experience_available"):
            pool.append("Walk me through one responsibility from your experience and explain how you approached it.")

        pool = list(dict.fromkeys(pool))
        random.shuffle(pool)
        selected = pool[:min(count, len(pool))]

        if difficulty == "beginner":
            selected.insert(0, f"Give a brief introduction to yourself as an aspiring {role}.")
        elif difficulty == "advanced":
            selected.append(f"For a {role} role, describe a technical trade-off you would evaluate before choosing an implementation approach.")

        return [{"text": q, "kind": "primary"} for q in selected[:count]]


class AnswerEvaluatorAgent:
    """Give explainable local feedback; this is a practice rubric, not an AI judgment."""

    STAR_TERMS = ("situation", "task", "action", "result")
    DETAIL_TERMS = ("because", "for example", "for instance", "first", "then", "therefore", "result", "impact")

    @classmethod
    def evaluate(cls, question, answer, resume=None, category="technical"):
        answer = str(answer or "").strip()
        words = re.findall(r"\b[\w+#.-]+\b", answer)
        word_count = len(words)
        lower = answer.casefold()
        sentences = [s for s in re.split(r"[.!?]+", answer) if s.strip()]

        # Completeness: max 25
        if word_count >= 70:
            completeness = 25
        elif word_count >= 40:
            completeness = 20
        elif word_count >= 20:
            completeness = 14
        else:
            completeness = 7

        # Structure: max 25
        detail_hits = sum(term in lower for term in cls.DETAIL_TERMS)
        star_hits = sum(term in lower for term in cls.STAR_TERMS)
        if category == "behavioral":
            structure = min(25, 8 + star_hits * 5)
        else:
            structure = min(25, 10 + detail_hits * 4)

        # Resume relevance: max 25
        profile_terms = set()
        if resume:
            profile_text = " ".join([
                str(resume.target_role or ""), str(resume.skills or ""),
                str(resume.projects or ""), str(resume.experience or ""),
            ]).casefold()
            profile_terms = set(re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}", profile_text))
        answer_terms = set(re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}", lower))
        matched = answer_terms & profile_terms
        if profile_terms:
            relevance = min(25, 10 + len(matched) * 3)
        else:
            relevance = 15

        # Clarity: max 25
        if 2 <= len(sentences) <= 7 and 35 <= word_count <= 180:
            clarity = 25
        elif len(sentences) >= 2 and word_count >= 20:
            clarity = 19
        elif word_count > 180:
            clarity = 15
        else:
            clarity = 9

        score = min(100, completeness + structure + relevance + clarity)
        strengths, improvements = [], []
        if completeness >= 20:
            strengths.append("You gave enough detail to make the response understandable.")
        else:
            improvements.append("Add context and one concrete example; avoid one-line answers.")
        if category == "behavioral":
            if star_hits >= 3:
                strengths.append("Your answer includes several STAR elements.")
            else:
                improvements.append("Use STAR: explain the Situation, your Task, the Action you took and the Result.")
        elif detail_hits >= 2:
            strengths.append("You used explanation or example language to develop the answer.")
        else:
            improvements.append("Explain why your approach worked and include a specific example or step-by-step explanation.")
        if matched:
            strengths.append("Your answer mentions details that also appear in your saved resume.")
        else:
            improvements.append("Where relevant, connect the answer to a genuine skill or project on your resume.")
        if len(sentences) > 7 or word_count > 180:
            improvements.append("Keep the answer focused; lead with the key point and remove repeated details.")
        elif len(sentences) < 2:
            improvements.append("Use a few complete sentences so the interviewer can follow your reasoning.")
        if not strengths:
            strengths.append("Your response has been saved and can be reviewed in your practice history.")
        if not improvements:
            improvements.append("Practice delivering this answer naturally and be ready to explain the details you included.")

        return {
            "score": score,
            "word_count": word_count,
            "dimensions": [
                {"label": "Completeness", "score": completeness, "maximum": 25},
                {"label": "Structure", "score": structure, "maximum": 25},
                {"label": "Resume relevance", "score": relevance, "maximum": 25},
                {"label": "Clarity", "score": clarity, "maximum": 25},
            ],
            "strengths": strengths,
            "improvements": improvements,
        }


class STARCoachAgent:
    """Provide STAR-specific prompts for behavioral answers."""

    @staticmethod
    def coach(answer):
        lower = str(answer or "").casefold()
        checks = [
            ("Situation", ("situation", "when", "during", "while")),
            ("Task", ("task", "goal", "needed to", "responsible")),
            ("Action", ("i did", "i created", "i developed", "i analyzed", "i decided", "i worked")),
            ("Result", ("result", "outcome", "improved", "reduced", "delivered", "completed")),
        ]
        return [
            {"label": label, "present": any(term in lower for term in terms)}
            for label, terms in checks
        ]


class FollowUpAgent:
    """Create one probing follow-up based on the quality of the answer."""

    @staticmethod
    def next_question(evaluation, category):
        if evaluation["word_count"] < 25:
            return "Can you walk me through one specific example and explain exactly what you did?"
        if category == "behavioral":
            return "What was the result, and what would you do differently if you faced the same situation again?"
        if evaluation["score"] < 65:
            return "What was the main reason for choosing that approach, and what alternative did you consider?"
        return "What challenge did you encounter, and how did you verify that your solution worked?"


class ProgressCoachAgent:
    """Summarize recent saved practice attempts for the signed-in user."""

    @staticmethod
    def summary(user):
        records = list(InterviewPractice.objects.filter(user=user).order_by("-created_at")[:20])
        scores = [r.score for r in records]
        by_category = {}
        for record in records:
            by_category.setdefault(record.category, []).append(record.score)
        return {
            "attempts": len(records),
            "average": round(mean(scores)) if scores else 0,
            "categories": [
                {"name": key.replace("-", " ").title(), "average": round(mean(vals)), "attempts": len(vals)}
                for key, vals in by_category.items()
            ],
            "recent": records[:8],
        }


class InterviewOrchestratorAgent:
    """Coordinate resume analysis, question generation, evaluation and coaching."""

    analyst = ResumeAnalystAgent()
    interviewer = InterviewerAgent()
    evaluator = AnswerEvaluatorAgent()
    star_coach = STARCoachAgent()
    followup = FollowUpAgent()
    progress = ProgressCoachAgent()


@login_required
def interview_coach_home(request):
    resumes = BuilderResume.objects.filter(user=request.user).order_by("-updated_at")
    progress = ProgressCoachAgent.summary(request.user)
    return render(request, "resumes/interview_coach.html", {
        "features": INTERVIEW_FEATURES,
        "resumes": resumes[:5],
        "total_resumes": resumes.count(),
        "progress": progress,
        "agent_names": [
            "Resume Analyst", "Interviewer", "Answer Evaluator",
            "STAR Coach", "Follow-up Agent", "Progress Coach",
        ],
    })


@login_required
def interview_coach_feature_action(request, feature):
    config = INTERVIEW_FEATURES.get(feature)
    if not config:
        raise Http404("Interview Coach feature not found.")

    if feature == "interview-history":
        progress = ProgressCoachAgent.summary(request.user)
        return render(request, "resumes/interview_coach_detail.html", {
            "feature": config, "feature_slug": feature,
            "is_history": True, "progress": progress,
        })

    resumes = BuilderResume.objects.filter(user=request.user).order_by("-updated_at")
    session_key = f"interview_coach_{feature}"
    state = request.session.get(session_key)
    result = None

    if request.method == "POST":
        action = request.POST.get("action", "").strip()

        if action == "start":
            resume_id = request.POST.get("resume_id", "").strip()
            resume = get_object_or_404(BuilderResume, pk=resume_id, user=request.user)
            difficulty = request.POST.get("difficulty", "intermediate")
            if difficulty not in {"beginner", "intermediate", "advanced"}:
                difficulty = "intermediate"
            try:
                count = int(request.POST.get("question_count", "5"))
            except ValueError:
                count = 5
            count = count if count in {5, 10, 15} else 5
            profile = ResumeAnalystAgent.analyze(resume)

            if feature == "answer-feedback":
                custom_question = request.POST.get("custom_question", "").strip()
                if not custom_question:
                    messages.error(request, "Enter the interview question you want feedback on.")
                    return redirect("resumes:interview_coach_feature_action", feature=feature)
                questions = [{"text": custom_question[:1000], "kind": "primary"}]
            else:
                questions = InterviewerAgent.build_questions(config["kind"], profile, difficulty, count)

            state = {
                "resume_id": resume.pk,
                "resume_title": resume.title or resume.full_name,
                "difficulty": difficulty,
                "questions": questions,
                "index": 0,
                "completed": False,
                "attempts": [],
                "last_result": None,
            }
            request.session[session_key] = state
            request.session.modified = True
            return redirect("resumes:interview_coach_feature_action", feature=feature)

        if action == "reset":
            request.session.pop(session_key, None)
            return redirect("resumes:interview_coach_feature_action", feature=feature)

        if action == "submit":
            state = request.session.get(session_key)
            if not state:
                messages.error(request, "Start a practice session before submitting an answer.")
                return redirect("resumes:interview_coach_feature_action", feature=feature)
            if state.get("completed"):
                return redirect("resumes:interview_coach_feature_action", feature=feature)

            resume = get_object_or_404(BuilderResume, pk=state["resume_id"], user=request.user)
            answer = request.POST.get("answer", "").strip()
            if not answer:
                messages.error(request, "Type or dictate your answer before submitting.")
                return redirect("resumes:interview_coach_feature_action", feature=feature)
            if len(answer) > 12000:
                messages.error(request, "Keep your answer under 12,000 characters.")
                return redirect("resumes:interview_coach_feature_action", feature=feature)

            current = state["questions"][state["index"]]
            evaluation = AnswerEvaluatorAgent.evaluate(current["text"], answer, resume, config["kind"])
            star_check = STARCoachAgent.coach(answer) if config["kind"] == "behavioral" else []
            record = InterviewPractice.objects.create(
                user=request.user,
                resume=resume,
                category=feature,
                question=current["text"],
                answer=answer,
                score=evaluation["score"],
                feedback=(
                    "Strengths:\n- " + "\n- ".join(evaluation["strengths"])
                    + "\n\nImprovements:\n- " + "\n- ".join(evaluation["improvements"])
                ),
            )
            attempt = {
                "record_id": record.pk,
                "question": current["text"],
                "score": evaluation["score"],
                "word_count": evaluation["word_count"],
            }
            state["attempts"].append(attempt)
            state["last_result"] = {
                **evaluation,
                "question": current["text"],
                "answer": answer,
                "star_check": star_check,
                "is_followup": current.get("kind") == "followup",
            }

            # Ask one targeted follow-up after each main question, not after a follow-up.
            if current.get("kind") == "primary":
                follow_up = FollowUpAgent.next_question(evaluation, config["kind"])
                state["questions"].insert(state["index"] + 1, {"text": follow_up, "kind": "followup"})

            state["index"] += 1
            if state["index"] >= len(state["questions"]):
                state["completed"] = True
                scores = [a["score"] for a in state["attempts"]]
                state["final_average"] = round(mean(scores)) if scores else 0
            request.session[session_key] = state
            request.session.modified = True
            return redirect("resumes:interview_coach_feature_action", feature=feature)

    state = request.session.get(session_key)
    resume = None
    current_question = None
    if state:
        resume = get_object_or_404(BuilderResume, pk=state["resume_id"], user=request.user)
        if not state.get("completed"):
            current_question = state["questions"][state["index"]]
        result = state.get("last_result")

    progress = ProgressCoachAgent.summary(request.user)
    return render(request, "resumes/interview_coach_detail.html", {
        "feature": config,
        "feature_slug": feature,
        "resumes": resumes,
        "state": state,
        "resume": resume,
        "current_question": current_question,
        "result": result,
        "progress": progress,
        "is_history": False,
        "difficulty_choices": [
            ("beginner", "Beginner"),
            ("intermediate", "Intermediate"),
            ("advanced", "Advanced"),
        ],
    })
