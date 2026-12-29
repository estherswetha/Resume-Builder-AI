from django.contrib import admin
from .models import InterviewPractice


@admin.register(InterviewPractice)
class InterviewPracticeAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "category",
        "score",
        "created_at",
    )

    list_filter = (
        "category",
        "created_at",
    )

    search_fields = (
        "user__username",
        "question",
        "answer",
    )

    readonly_fields = (
        "created_at",
    )