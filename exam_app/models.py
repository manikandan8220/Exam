from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Exam(models.Model):
    title = models.CharField(max_length=255)
    duration = models.PositiveIntegerField(default=30)  # minutes
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.title

class Question(models.Model):
    exam = models.ForeignKey(Exam, related_name="questions", on_delete=models.CASCADE)
    text = models.TextField()
    option1 = models.CharField(max_length=255)
    option2 = models.CharField(max_length=255)
    option3 = models.CharField(max_length=255)
    option4 = models.CharField(max_length=255)
    correct_answer = models.CharField(max_length=2, default="1")  # "1","2","3","4"

    def __str__(self):
        return f"{self.exam.title} — {self.text[:50]}"

class StudentExam(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    started = models.BooleanField(default=False)
    completed = models.BooleanField(default=False)
    score = models.IntegerField(default=0)
    attempted_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user.username} — {self.exam.title}"

class StudentAnswer(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected = models.CharField(max_length=2, default="0")  # store "1"-"4"
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user.username} — Q{self.question.id}"

class ProctorLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, null=True, blank=True)
    alert_type = models.CharField(max_length=255)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user.username} — {self.alert_type}"
