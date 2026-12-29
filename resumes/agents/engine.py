"""Six cooperating agents for ResumeGen.AI interview practice.

Question generation and written coaching optionally use local Ollama.
If Ollama is unavailable, offline Python question banks and rubric feedback
remain available. Practice scores are not hiring predictions.
"""

import random
import re
from statistics import mean

from ..models import InterviewPractice
from .ollama_service import (
    coach_answer,
    generate_questions,
    ollama_status,
)

QUESTION_BANK = {
    "technical": [
        "Explain the difference between a list and a tuple in Python.",
        "How do Python dictionaries work, and when would you use one?",
        "Explain exception handling and give an example from a project.",
        "What is the difference between a Python iterator and a generator?",
        "Explain Django's request-response lifecycle.",
        "What is Django ORM, and why is it useful?",
        "How would you design Django models for users and their resumes?",
        "What is the difference between authentication and authorization?",
        "How do GET, POST, PUT and DELETE differ in a REST API?",
        "How would you validate and secure data submitted through a Django form?",
        "Explain SQL INNER JOIN and LEFT JOIN with a practical example.",
        "How would you find duplicate records in a SQL table?",
        "What is a database index, and what trade-offs does it introduce?",
        "How do you debug a slow database query?",
        "Explain the difference between HTML, CSS and JavaScript.",
        "How would you make a web page responsive on mobile devices?",
        "What is Git branching, and how do you resolve a merge conflict?",
        "How would you test a Django view that requires a logged-in user?",
        "Explain how you would design a secure file-upload feature.",
        "Describe the architecture of a project you built and explain its data flow.",
        "How would you protect secrets such as API keys in a Django project?",
        "What is the difference between a process and a thread?",
        "How would you improve the performance of a Python application?",
        "Explain how you would troubleshoot an HTTP 500 error in Django.",
    ],
    "hr": [
        "Tell me about yourself and the kind of role you are seeking.",
        "Why are you interested in this role?",
        "What are your strongest professional or technical qualities?",
        "What is one skill you are actively improving?",
        "Why should we consider you for this position?",
        "Describe a project you are proud of and your contribution to it.",
        "How do you respond when you receive constructive feedback?",
        "What kind of team environment helps you do your best work?",
        "How do you organize your work when several tasks are due at once?",
        "What are your short-term learning and career goals?",
        "What would you like to learn in your first three months in this role?",
        "What questions would you ask an interviewer before accepting an offer?",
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
        "Tell me about a time you explained a technical idea to a non-technical person.",
        "Describe a time you improved a process or made a task more efficient.",
    ],
}


class ResumeAnalystAgent:
    """Build a compact profile from the candidate's saved resume."""

    @staticmethod
    def analyze(resume):
        def split(value):
            return [
                item.strip(" -\t")
                for item in re.split(r"[,;\n|•]+", str(value or ""))
                if item.strip(" -\t")
            ]

        return {
            "name": str(resume.full_name or "Candidate"),
            "role": str(resume.target_role or "your target role"),
            "skills": split(resume.skills)[:15],
            "projects": split(resume.projects)[:6],
            "experience_available": bool(str(resume.experience or "").strip()),
        }


class InterviewerAgent:
    """Generate role-matched questions with Ollama or use the offline bank."""

    @staticmethod
    def build_questions(category, profile, difficulty="intermediate", count=5):
        count = max(1, min(int(count), 15))

        if category == "mixed":
            pool = QUESTION_BANK["technical"] + QUESTION_BANK["hr"] + QUESTION_BANK["behavioral"]
        else:
            pool = list(QUESTION_BANK.get(category, []))

        role = profile.get("role", "your target role")
        for skill in profile.get("skills", [])[:8]:
            pool.append(
                f"Explain a practical use of {skill} and describe a problem it can help solve."
            )
            pool.append(
                f"What are the strengths, limitations and common use cases of {skill}?"
            )

        if profile.get("projects"):
            pool.append(
                "Choose one project from your resume. Explain its architecture, your contribution and one challenge you addressed."
            )
        if profile.get("experience_available"):
            pool.append(
                "Walk me through one responsibility from your experience and explain how you approached it."
            )

        if difficulty == "beginner":
            pool.extend([
                f"Give a short introduction to yourself as an aspiring {role}.",
                f"Which basic concepts should a beginner in {role} understand first?",
            ])
        elif difficulty == "advanced":
            pool.extend([
                f"For a {role} role, describe a technical trade-off you would evaluate before choosing an implementation.",
                f"How would you diagnose and improve a production issue in a {role} project?",
            ])

        pool = list(dict.fromkeys(pool))
        random.shuffle(pool)

        # Use the local LLM when available. An empty result safely triggers fallback.
        try:
            ai_questions = generate_questions(
                profile=profile,
                category=category,
                difficulty=difficulty,
                count=count,
            )
        except Exception:
            ai_questions = []

        clean_ai_questions = []
        for item in ai_questions if isinstance(ai_questions, list) else []:
            if isinstance(item, str):
                question = item.strip()[:600]
                if question and question not in clean_ai_questions:
                    clean_ai_questions.append(question)

        selected = clean_ai_questions[:count]

        # Fill any missing slots with distinct offline questions.
        if len(selected) < count:
            for question in pool:
                if question not in selected:
                    selected.append(question)
                if len(selected) >= count:
                    break

        return [
            {"text": question, "kind": "primary"}
            for question in selected[:count]
        ]


class AnswerEvaluatorAgent:
    """Give explainable local feedback on completeness, structure and clarity."""

    DETAIL_TERMS = (
        "because", "for example", "for instance", "first", "then",
        "therefore", "result", "impact",
    )

    @classmethod
    def evaluate(cls, question, answer, resume=None, category="technical"):
        answer = str(answer or "").strip()
        words = re.findall(r"\b[\w+#.-]+\b", answer)
        word_count = len(words)
        lower = answer.casefold()
        sentences = [part for part in re.split(r"[.!?]+", answer) if part.strip()]

        completeness = (
            25 if word_count >= 70 else
            20 if word_count >= 40 else
            14 if word_count >= 20 else 7
        )

        detail_hits = sum(term in lower for term in cls.DETAIL_TERMS)
        star_hits = sum(term in lower for term in ("situation", "task", "action", "result"))
        if category == "behavioral":
            structure = min(25, 8 + star_hits * 5)
        else:
            structure = min(25, 10 + detail_hits * 4)

        profile_text = ""
        if resume:
            profile_text = " ".join([
                str(resume.target_role or ""),
                str(resume.skills or ""),
                str(resume.projects or ""),
                str(resume.experience or ""),
            ]).casefold()

        profile_terms = set(re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}", profile_text))
        answer_terms = set(re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}", lower))
        matched = answer_terms & profile_terms
        relevance = min(25, 10 + len(matched) * 3) if profile_terms else 15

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
            strengths.append("You provided enough detail to explain your thinking.")
        else:
            improvements.append("Add context and one concrete example; avoid one-line answers.")

        if category == "behavioral":
            if star_hits >= 3:
                strengths.append("Your answer includes several STAR elements.")
            else:
                improvements.append(
                    "Use STAR: explain the Situation, your Task, the Action you took and the Result."
                )
        elif detail_hits >= 2:
            strengths.append("You used explanation or example language to develop your answer.")
        else:
            improvements.append(
                "Explain why your approach worked and include a specific example or step-by-step explanation."
            )

        if matched:
            strengths.append("Your answer mentions details also present in your saved resume.")
        else:
            improvements.append(
                "Where relevant, connect the answer to a genuine skill or project from your resume."
            )

        if len(sentences) > 7 or word_count > 180:
            improvements.append(
                "Keep the answer focused; lead with the key point and remove repeated details."
            )
        elif len(sentences) < 2:
            improvements.append(
                "Use a few complete sentences so the interviewer can follow your reasoning."
            )

        if not strengths:
            strengths.append("Your response has been saved and can be reviewed in your practice history.")
        if not improvements:
            improvements.append(
                "Practice delivering this answer naturally and be ready to explain the details you included."
            )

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
    """Check whether a behavioral response covers all four STAR elements."""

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
    """Ask a probing question based on the answer and interview category."""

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
    """Summarize recent persisted practice records for one signed-in user."""

    @staticmethod
    def summary(user):
        records = list(
            InterviewPractice.objects.filter(user=user).order_by("-created_at")[:20]
        )
        scores = [record.score for record in records]
        by_category = {}
        for record in records:
            by_category.setdefault(record.category, []).append(record.score)

        return {
            "attempts": len(records),
            "average": round(mean(scores)) if scores else 0,
            "categories": [
                {
                    "name": key.replace("-", " ").title(),
                    "average": round(mean(values)),
                    "attempts": len(values),
                }
                for key, values in by_category.items()
            ],
            "recent": records[:8],
        }


class InterviewOrchestratorAgent:
    """Coordinate all agents for session creation and answer evaluation."""

    @staticmethod
    def start_session(
        resume,
        category,
        difficulty="intermediate",
        question_count=5,
        custom_question="",
    ):
        profile = ResumeAnalystAgent.analyze(resume)

        if category == "custom":
            text = str(custom_question or "").strip()
            if not text:
                raise ValueError("Enter the interview question you want feedback on.")
            questions = [{"text": text[:1000], "kind": "primary"}]
        else:
            questions = InterviewerAgent.build_questions(
                category,
                profile,
                difficulty=difficulty,
                count=question_count,
            )

        if not questions:
            raise ValueError("No interview questions could be created. Please try again.")

        return {
            "resume_id": resume.pk,
            "resume_title": resume.title or resume.full_name,
            "profile": profile,
            "difficulty": difficulty,
            "questions": questions,
            "index": 0,
            "completed": False,
            "attempts": [],
            "last_result": None,
            "final_average": 0,
        }

    @staticmethod
    def evaluate_answer(question, answer, resume, category):
        # The numeric score is calculated locally using the transparent rubric.
        evaluation = AnswerEvaluatorAgent.evaluate(question, answer, resume, category)
        star_check = STARCoachAgent.coach(answer) if category == "behavioral" else []
        follow_up = FollowUpAgent.next_question(evaluation, category)
        ai_generated = False

        # Ollama only enriches the written coaching and follow-up question.
        # It does not change the numeric practice score.
        try:
            ai_result = coach_answer(
                question=question,
                answer=answer,
                profile=ResumeAnalystAgent.analyze(resume),
                category=category,
            )
        except Exception:
            ai_result = None

        if isinstance(ai_result, dict):
            ai_strengths = ai_result.get("strengths", [])
            ai_improvements = ai_result.get("improvements", [])
            ai_follow_up = ai_result.get("follow_up", "")

            if (
                isinstance(ai_strengths, list)
                and isinstance(ai_improvements, list)
                and isinstance(ai_follow_up, str)
                and ai_strengths
                and ai_improvements
                and ai_follow_up.strip()
            ):
                # Prefer the model's context-specific comments, while preserving
                # the local rubric comments as additional grounded guidance.
                merged_strengths = list(ai_strengths[:4]) + evaluation["strengths"]
                merged_improvements = list(ai_improvements[:4]) + evaluation["improvements"]
                evaluation["strengths"] = list(dict.fromkeys(
                    str(item).strip() for item in merged_strengths if str(item).strip()
                ))[:6]
                evaluation["improvements"] = list(dict.fromkeys(
                    str(item).strip() for item in merged_improvements if str(item).strip()
                ))[:6]
                follow_up = ai_follow_up.strip()[:600]
                ai_generated = True

        return {
            **evaluation,
            "star_check": star_check,
            "follow_up": follow_up,
            "ai_generated": ai_generated,
        }
