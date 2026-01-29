from __future__ import annotations

from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import ChoiceForm, LoginForm, QuestionForm, QuizForm, RegisterForm
from .models import AttemptAnswer, Choice, Question, Quiz, QuizAttempt, User


def _is_admin(user: User) -> bool:
    return user.is_authenticated and user.is_admin


@require_http_methods(["GET", "POST"])
def login_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect("dashboard")
    return render(request, "auth/login.html", {"form": form})


@login_required
def logout_view(request: HttpRequest) -> HttpResponse:
    logout(request)
    return redirect("login")


@require_http_methods(["GET", "POST"])
def register_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user: User = form.save(commit=False)
        user.role = User.Role.STUDENT
        user.save()
        messages.success(request, "Registration successful. Please log in.")
        return redirect("login")
    return render(request, "auth/register.html", {"form": form})


@login_required
@require_GET
def dashboard(request: HttpRequest) -> HttpResponse:
    quizzes = Quiz.objects.filter(is_active=True).order_by("-created_at")
    attempts = (
        QuizAttempt.objects.filter(user=request.user)
        .select_related("quiz")
        .order_by("-started_at")[:10]
    )

    # Basic analytics for the logged-in user
    user_attempts = QuizAttempt.objects.filter(user=request.user, completed_at__isnull=False)
    total_attempts = user_attempts.count()
    avg_score = None
    if total_attempts:
        avg_score = round(
            sum(a.score for a in user_attempts) / max(1, sum(a.total_questions for a in user_attempts)) * 100,
            2,
        )

    context = {
        "quizzes": quizzes,
        "attempts": attempts,
        "total_attempts": total_attempts,
        "avg_score": avg_score,
    }
    return render(request, "dashboard.html", context)


@login_required
@require_POST
def start_quiz(request: HttpRequest, quiz_id: int) -> HttpResponse:
    quiz = get_object_or_404(Quiz, pk=quiz_id, is_active=True)
    existing_attempt = QuizAttempt.objects.filter(user=request.user, quiz=quiz, completed_at__isnull=True).first()
    if existing_attempt:
        attempt = existing_attempt
    else:
        attempt = QuizAttempt.objects.create(
            user=request.user,
            quiz=quiz,
            total_questions=quiz.total_questions,
        )
    return redirect("take_quiz", quiz_id=quiz.id)


@login_required
@require_http_methods(["GET", "POST"])
def take_quiz(request: HttpRequest, quiz_id: int) -> HttpResponse:
    quiz = get_object_or_404(Quiz, pk=quiz_id, is_active=True)
    attempt = QuizAttempt.objects.filter(user=request.user, quiz=quiz).order_by("-started_at").first()
    if not attempt:
        return redirect("dashboard")

    time_limit = timedelta(minutes=quiz.time_limit_minutes)
    deadline = attempt.started_at + time_limit
    now = timezone.now()
    time_left = max(0, int((deadline - now).total_seconds()))

    if request.method == "POST":
        if now > deadline:
            messages.error(request, "Time is up! Your quiz has been submitted automatically.")
        answers = {}
        for question in quiz.questions.all():
            key = f"question_{question.id}"
            choice_id = request.POST.get(key)
            if choice_id:
                answers[question.id] = int(choice_id)

        correct = 0
        for question in quiz.questions.all():
            choice_id = answers.get(question.id)
            if not choice_id:
                continue
            choice = get_object_or_404(Choice, pk=choice_id, question=question)
            is_correct = choice.is_correct
            AttemptAnswer.objects.update_or_create(
                attempt=attempt,
                question=question,
                defaults={"selected_choice": choice, "is_correct": is_correct},
            )
            if is_correct:
                correct += 1

        attempt.score = correct
        attempt.total_questions = quiz.total_questions
        attempt.completed_at = timezone.now()
        attempt.save()

        return redirect("view_result", attempt_id=attempt.id)

    if time_left <= 0:
        messages.error(request, "Time is up! Please start the quiz again.")
        return redirect("dashboard")

    questions = quiz.questions.prefetch_related("choices")
    context = {
        "quiz": quiz,
        "questions": questions,
        "attempt": attempt,
        "time_left": time_left,
    }
    return render(request, "quiz/take_quiz.html", context)


@login_required
@require_GET
def view_result(request: HttpRequest, attempt_id: int) -> HttpResponse:
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related("quiz", "user"),
        pk=attempt_id,
        user=request.user,
    )
    answers = attempt.answers.select_related("question", "selected_choice")
    percent = 0
    if attempt.total_questions:
        percent = round(attempt.score / attempt.total_questions * 100, 2)

    context = {
        "attempt": attempt,
        "answers": answers,
        "percent": percent,
    }
    return render(request, "quiz/result.html", context)


def admin_required(view_func):
    return user_passes_test(_is_admin, login_url="login")(view_func)


@login_required
@admin_required
@require_GET
def admin_quiz_list(request: HttpRequest) -> HttpResponse:
    quizzes = Quiz.objects.all().order_by("-created_at")
    return render(request, "admin/quizzes/list.html", {"quizzes": quizzes})


@login_required
@admin_required
@require_http_methods(["GET", "POST"])
def admin_quiz_create(request: HttpRequest) -> HttpResponse:
    form = QuizForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        quiz: Quiz = form.save(commit=False)
        quiz.created_by = request.user
        quiz.save()
        messages.success(request, "Quiz created.")
        return redirect("admin_question_list", quiz_id=quiz.id)
    return render(request, "admin/quizzes/form.html", {"form": form, "quiz": None})


@login_required
@admin_required
@require_http_methods(["GET", "POST"])
def admin_quiz_edit(request: HttpRequest, quiz_id: int) -> HttpResponse:
    quiz = get_object_or_404(Quiz, pk=quiz_id)
    form = QuizForm(request.POST or None, instance=quiz)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Quiz updated.")
        return redirect("admin_quiz_list")
    return render(request, "admin/quizzes/form.html", {"form": form, "quiz": quiz})


@login_required
@admin_required
@require_POST
def admin_quiz_delete(request: HttpRequest, quiz_id: int) -> HttpResponse:
    quiz = get_object_or_404(Quiz, pk=quiz_id)
    quiz.delete()
    messages.success(request, "Quiz deleted.")
    return redirect("admin_quiz_list")


@login_required
@admin_required
@require_GET
def admin_question_list(request: HttpRequest, quiz_id: int) -> HttpResponse:
    quiz = get_object_or_404(Quiz, pk=quiz_id)
    questions = quiz.questions.prefetch_related("choices")
    return render(request, "admin/questions/list.html", {"quiz": quiz, "questions": questions})


@login_required
@admin_required
@require_http_methods(["GET", "POST"])
def admin_question_create(request: HttpRequest, quiz_id: int) -> HttpResponse:
    quiz = get_object_or_404(Quiz, pk=quiz_id)
    form = QuestionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        question: Question = form.save(commit=False)
        question.quiz = quiz
        question.save()
        messages.success(request, "Question created.")
        return redirect("admin_question_list", quiz_id=quiz.id)
    return render(request, "admin/questions/form.html", {"quiz": quiz, "form": form, "question": None})


@login_required
@admin_required
@require_http_methods(["GET", "POST"])
def admin_question_edit(request: HttpRequest, quiz_id: int, question_id: int) -> HttpResponse:
    quiz = get_object_or_404(Quiz, pk=quiz_id)
    question = get_object_or_404(Question, pk=question_id, quiz=quiz)
    form = QuestionForm(request.POST or None, instance=question)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Question updated.")
        return redirect("admin_question_list", quiz_id=quiz.id)
    return render(
        request,
        "admin/questions/form.html",
        {"quiz": quiz, "form": form, "question": question},
    )


@login_required
@admin_required
@require_POST
def admin_question_delete(request: HttpRequest, quiz_id: int, question_id: int) -> HttpResponse:
    quiz = get_object_or_404(Quiz, pk=quiz_id)
    question = get_object_or_404(Question, pk=question_id, quiz=quiz)
    question.delete()
    messages.success(request, "Question deleted.")
    return redirect("admin_question_list", quiz_id=quiz.id)


@login_required
@admin_required
@require_http_methods(["GET", "POST"])
def admin_choice_create(request: HttpRequest, question_id: int) -> HttpResponse:
    question = get_object_or_404(Question, pk=question_id)
    form = ChoiceForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        choice: Choice = form.save(commit=False)
        choice.question = question
        choice.save()
        messages.success(request, "Choice created.")
        return redirect("admin_question_list", quiz_id=question.quiz.id)
    return render(
        request,
        "admin/choices/form.html",
        {"form": form, "question": question, "choice": None},
    )


@login_required
@admin_required
@require_http_methods(["GET", "POST"])
def admin_choice_edit(request: HttpRequest, choice_id: int) -> HttpResponse:
    choice = get_object_or_404(Choice, pk=choice_id)
    form = ChoiceForm(request.POST or None, instance=choice)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Choice updated.")
        return redirect("admin_question_list", quiz_id=choice.question.quiz.id)
    return render(
        request,
        "admin/choices/form.html",
        {"form": form, "question": choice.question, "choice": choice},
    )


@login_required
@admin_required
@require_POST
def admin_choice_delete(request: HttpRequest, choice_id: int) -> HttpResponse:
    choice = get_object_or_404(Choice, pk=choice_id)
    quiz_id = choice.question.quiz.id
    choice.delete()
    messages.success(request, "Choice deleted.")
    return redirect("admin_question_list", quiz_id=quiz_id)


# JSON APIs


@login_required
@require_GET
def api_quiz_list(request: HttpRequest) -> JsonResponse:
    quizzes = Quiz.objects.filter(is_active=True).values("id", "title", "description", "time_limit_minutes")
    return JsonResponse({"quizzes": list(quizzes)})


@login_required
@require_GET
def api_quiz_detail(request: HttpRequest, quiz_id: int) -> JsonResponse:
    quiz = get_object_or_404(Quiz, pk=quiz_id, is_active=True)
    questions = []
    for q in quiz.questions.prefetch_related("choices"):
        questions.append(
            {
                "id": q.id,
                "text": q.text,
                "choices": [{"id": c.id, "text": c.text} for c in q.choices.all()],
            }
        )
    data = {
        "id": quiz.id,
        "title": quiz.title,
        "description": quiz.description,
        "time_limit_minutes": quiz.time_limit_minutes,
        "questions": questions,
    }
    return JsonResponse(data)


@login_required
@admin_required
@require_GET
def api_quiz_analytics(request: HttpRequest, quiz_id: int) -> JsonResponse:
    quiz = get_object_or_404(Quiz, pk=quiz_id)
    attempts = QuizAttempt.objects.filter(quiz=quiz, completed_at__isnull=False)
    total_attempts = attempts.count()
    avg_score = 0.0
    if total_attempts:
        avg_score = round(
            sum(a.score for a in attempts) / max(1, sum(a.total_questions for a in attempts)) * 100,
            2,
        )
    return JsonResponse(
        {
            "quiz_id": quiz.id,
            "total_attempts": total_attempts,
            "avg_score_percent": avg_score,
        }
    )

