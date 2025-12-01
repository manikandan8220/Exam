from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.auth.models import User
from .models import Exam, Question, StudentExam, StudentAnswer
from .proctor import detect_face, detect_multiple_persons
import base64, cv2, numpy as np
import re

# ----------------------------
# Overview Page
# ----------------------------
def overview(request):
    return render(request, "overview.html")


# ----------------------------
# Email + Password Login
# ----------------------------
def login_view(request):
    if request.session.get("user_id"):
        return redirect("dashboard")

    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")

        # Validate email
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            messages.error(request, "Invalid Email! '@' must be included.")
            return redirect("login")

        # Correct password for demo
        correct_password = "Admin@123"
        if password != correct_password:
            messages.error(request, "Incorrect Password!")
            return redirect("login")

        # Get or create a User object (optional)
        user, created = User.objects.get_or_create(
            username=email.split("@")[0],
            defaults={"email": email}
        )

        # Save session
        request.session["user_id"] = user.id
        request.session["name"] = user.username

        return redirect("dashboard")

    return render(request, "login.html")


# ----------------------------
# Logout
# ----------------------------
def logout_view(request):
    request.session.flush()
    return redirect("login")


# ----------------------------
# Dashboard
# ----------------------------
def dashboard(request):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    name = request.session.get("name")
    exams = Exam.objects.all().order_by("-created_at")
    return render(request, "dashboard.html", {"exams": exams, "name": name})


# ----------------------------
# Exam Start
# ----------------------------
def exam_start(request, exam_id):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    user = get_object_or_404(User, id=user_id)
    exam = get_object_or_404(Exam, id=exam_id)

    # Get or create StudentExam object using user ForeignKey
    StudentExam.objects.get_or_create(user=user, exam=exam)

    return render(request, "exam_start.html", {"exam": exam, "name": user.username})


# ----------------------------
# Exam Write
# ----------------------------
def exam_write(request, exam_id):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    user = get_object_or_404(User, id=user_id)
    exam = get_object_or_404(Exam, id=exam_id)
    questions = exam.questions.all()

    if request.method == "POST":
        score = 0
        for q in questions:
            ans = request.POST.get(str(q.id))
            if ans:
                StudentAnswer.objects.create(
                    user=user,
                    exam=exam,
                    question=q,
                    selected=ans
                )
                if ans == q.correct_answer:
                    score += 1

        record = StudentExam.objects.get(user=user, exam=exam)
        record.score = score
        record.completed = True
        record.save()

        return redirect("exam_finish", exam_id=exam.id)

    return render(request, "exam_write.html", {"exam": exam, "questions": questions, "name": user.username})


# ----------------------------
# Proctor API
# ----------------------------
def proctor_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request"})

    image_data = request.POST.get("image", "")
    if not image_data:
        return JsonResponse({"error": "no image"})

    try:
        image_data = image_data.split(",")[1]
        decoded = base64.b64decode(image_data)
        np_img = np.frombuffer(decoded, np.uint8)
        frame = cv2.imdecode(np_img, cv2.IMREAD_COLOR)
    except Exception:
        return JsonResponse({"error": "invalid image"})

    if not detect_face(frame):
        return JsonResponse({"alert": "No face detected"})
    if detect_multiple_persons(frame):
        return JsonResponse({"alert": "Multiple persons detected"})

    return JsonResponse({"alert": "ok"})


# ----------------------------
# Exam Finish
# ----------------------------
def exam_finish(request, exam_id):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    user = get_object_or_404(User, id=user_id)
    exam = get_object_or_404(Exam, id=exam_id)
    result = StudentExam.objects.filter(user=user, exam=exam).first()

    return render(request, "exam_finish.html", {"exam": exam, "result": result, "name": user.username})


# ----------------------------
# Result View
# ----------------------------
def result_view(request, exam_id):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    user = get_object_or_404(User, id=user_id)
    exam = get_object_or_404(Exam, id=exam_id)
    result = StudentExam.objects.filter(user=user, exam=exam).first()

    return render(request, "result.html", {"result": result, "name": user.username})
