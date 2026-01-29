from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register_view, name="register"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("quiz/<int:quiz_id>/start/", views.start_quiz, name="start_quiz"),
    path("quiz/<int:quiz_id>/take/", views.take_quiz, name="take_quiz"),
    path("attempt/<int:attempt_id>/result/", views.view_result, name="view_result"),
    path("admin/quizzes/", views.admin_quiz_list, name="admin_quiz_list"),
    path("admin/quizzes/create/", views.admin_quiz_create, name="admin_quiz_create"),
    path("admin/quizzes/<int:quiz_id>/edit/", views.admin_quiz_edit, name="admin_quiz_edit"),
    path("admin/quizzes/<int:quiz_id>/delete/", views.admin_quiz_delete, name="admin_quiz_delete"),
    path("admin/quizzes/<int:quiz_id>/questions/", views.admin_question_list, name="admin_question_list"),
    path("admin/quizzes/<int:quiz_id>/questions/create/", views.admin_question_create, name="admin_question_create"),
    path(
        "admin/quizzes/<int:quiz_id>/questions/<int:question_id>/edit/",
        views.admin_question_edit,
        name="admin_question_edit",
    ),
    path(
        "admin/quizzes/<int:quiz_id>/questions/<int:question_id>/delete/",
        views.admin_question_delete,
        name="admin_question_delete",
    ),
    path(
        "admin/questions/<int:question_id>/choices/create/",
        views.admin_choice_create,
        name="admin_choice_create",
    ),
    path(
        "admin/choices/<int:choice_id>/edit/",
        views.admin_choice_edit,
        name="admin_choice_edit",
    ),
    path(
        "admin/choices/<int:choice_id>/delete/",
        views.admin_choice_delete,
        name="admin_choice_delete",
    ),
    # Basic JSON APIs
    path("api/quizzes/", views.api_quiz_list, name="api_quiz_list"),
    path("api/quizzes/<int:quiz_id>/", views.api_quiz_detail, name="api_quiz_detail"),
    path("api/quizzes/<int:quiz_id>/analytics/", views.api_quiz_analytics, name="api_quiz_analytics"),
]

