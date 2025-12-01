from django.contrib import admin
from .models import Exam, Question, StudentExam, StudentAnswer, ProctorLog

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("title", "duration", "created_at")
    search_fields = ("title",)
    readonly_fields = ("created_at",)

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("short_text", "exam", "correct_answer")
    list_filter = ("exam",)
    search_fields = ("text",)
    def short_text(self, obj):
        return obj.text[:80]
    short_text.short_description = "Question"

@admin.register(StudentExam)
class StudentExamAdmin(admin.ModelAdmin):
    list_display = ("user", "exam", "score", "started", "completed", "attempted_at")
    list_filter = ("exam", "completed")

@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    list_display = ("user", "exam", "question", "selected", "created_at")
    list_filter = ("exam",)

@admin.register(ProctorLog)
class ProctorLogAdmin(admin.ModelAdmin):
    list_display = ("user", "exam", "alert_type", "created_at")
    list_filter = ("alert_type",)
