# Online Quiz Platform

A secure, scalable, production-ready online quiz platform built with **Django**, featuring role-based access control, timed quizzes, automatic scoring, and basic analytics.

## Features

- **User roles**:
  - **Admin**: create, edit, delete quizzes, questions, and choices.
  - **Student/User**: take quizzes, view results and personal analytics.
- **Authentication**:
  - Secure registration and login (hashed passwords via Django auth).
  - Role-based access control for admin-only areas.
- **Quiz engine**:
  - Multiple-choice questions with one correct answer.
  - Timed quizzes with automatic submission when time expires (via JS timer).
  - Automatic scoring and result summary.
- **Analytics**:
  - Per-user: total attempts, average score.
  - Per-quiz (API): total attempts, average score percentage.

## Technology stack

- **Backend**: Python, Django
- **Frontend**: HTML, CSS, vanilla JavaScript
- **Database**: SQLite by default (easily switchable to PostgreSQL)
- **Auth**: Django session-based authentication
- **API**: Basic REST-style JSON endpoints for quizzes and analytics

## Project structure

```text
Online Quiz Platform/
  manage.py
  requirements.txt
  README.md
  quiz_platform/
    __init__.py
    settings.py
    urls.py
    wsgi.py
    asgi.py
  quizzes/
    __init__.py
    admin.py
    forms.py
    models.py
    views.py
    urls.py
  templates/
    base.html
    auth/
      login.html
      register.html
    dashboard.html
    quiz/
      take_quiz.html
      result.html
    admin/
      quizzes/
        list.html
        form.html
      questions/
        list.html
        form.html
      choices/
        form.html
  static/
    css/
      styles.css
    js/
      quiz_timer.js
```

## Database schema (core tables)

- **User (`quizzes_user`)**
  - Inherits from Django `AbstractUser`.
  - Fields: `username`, `email`, `password`, `role` (`admin` or `student`), plus standard Django auth fields.

- **Quiz (`quizzes_quiz`)**
  - `title`, `description`, `time_limit_minutes`, `is_active`
  - `created_by` → `User`
  - `created_at`, `updated_at`

- **Question (`quizzes_question`)**
  - `quiz` → `Quiz`
  - `text`, `order`

- **Choice (`quizzes_choice`)**
  - `question` → `Question`
  - `text`, `is_correct`

- **QuizAttempt (`quizzes_quizattempt`)**
  - `user` → `User`
  - `quiz` → `Quiz`
  - `started_at`, `completed_at`
  - `score`, `total_questions`

- **AttemptAnswer (`quizzes_attemptanswer`)**
  - `attempt` → `QuizAttempt`
  - `question` → `Question`
  - `selected_choice` → `Choice` (nullable)
  - `is_correct`
  - Unique per (`attempt`, `question`)

## Running the project locally

### 1. Create and activate a virtual environment (recommended)

From the project root (`Online Quiz Platform`):

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# or CMD
.venv\Scripts\activate.bat
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Apply migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Create a superuser (admin)

```bash
python manage.py createsuperuser
```

During creation, you can also set `role=admin` for this user using the Django admin later (see below).

### 5. Run the development server

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` in your browser.

## Usage

### Admin flow

1. Log in as a superuser (or any user with `role="admin"` / `is_staff=True`).
2. Navigate to the admin quiz management UI:
   - Use the `Admin` link in the header, or
   - Visit `/quizzes/admin/quizzes/`.
3. Create a quiz, then add questions and choices.
4. Ensure each question has at least one correct choice (`is_correct=True`).

Only admins can access the `admin/*` quiz, question, and choice management views.

### Student/User flow

1. Register via `/quizzes/register/`.
2. Log in via `/quizzes/login/`.
3. On the **Dashboard**:
   - See all available active quizzes.
   - Start a quiz (creates an attempt).
   - Take a timed quiz (countdown enforced client-side, server-side deadline check).
   - View recent attempts and personal analytics (total attempts and average score).

## REST-style API endpoints

All endpoints require authentication.

- **GET** `/quizzes/api/quizzes/`
  - Returns list of active quizzes.
- **GET** `/quizzes/api/quizzes/<quiz_id>/`
  - Returns quiz detail with questions and choices.
- **GET** `/quizzes/api/quizzes/<quiz_id>/analytics/` (admin-only)
  - Returns total attempts and average score percentage for a quiz.

## Security & best practices

- **Authentication & sessions**:
  - Django session-based auth.
  - Passwords are hashed using Django's password hashing framework.
- **Authorization / RBAC**:
  - Custom `User` model with `role` field (`admin`/`student`).
  - Admin-only views wrapped with a custom `admin_required` decorator using `user_passes_test`.
- **Input validation**:
  - Django `ModelForm` and `UserCreationForm` handle validation for quiz/question/choice and auth.
  - Server-side checks to ensure `Choice` belongs to the submitted `Question`.
- **Common web protections**:
  - CSRF protection for all POST forms.
  - Security-related settings enabled in `settings.py`:
    - `SECURE_BROWSER_XSS_FILTER`
    - `SECURE_CONTENT_TYPE_NOSNIFF`
    - `SESSION_COOKIE_HTTPONLY`
    - `CSRF_COOKIE_HTTPONLY`
    - `X_FRAME_OPTIONS = "DENY"`
- **Logging**:
  - Basic console logging via Django's `LOGGING` config.

## Switching to PostgreSQL

Set environment variables before running `manage.py` commands:

```bash
set DB_ENGINE=django.db.backends.postgresql
set DB_NAME=quiz_platform
set DB_USER=youruser
set DB_PASSWORD=yourpassword
set DB_HOST=localhost
set DB_PORT=5432
```

On Linux/macOS, use `export` instead of `set`.

Then run migrations as usual.

## Deployment readiness (high level)

- Use `DEBUG=False` and set a strong `DJANGO_SECRET_KEY` in environment variables.
- Configure `ALLOWED_HOSTS` via `DJANGO_ALLOWED_HOSTS`.
- Collect static files:

```bash
python manage.py collectstatic
```

- Run behind a production WSGI/ASGI server (e.g., `gunicorn` or `uvicorn` with `quiz_platform.asgi:application`) and a reverse proxy like Nginx.
- Use a managed PostgreSQL instance for production data.

This provides a secure, modular, and maintainable baseline suitable for real-world deployment and further extension (e.g., advanced analytics, randomized questions, or per-question timing).

