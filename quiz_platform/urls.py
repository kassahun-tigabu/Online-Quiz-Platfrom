from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("quizzes/", include("quizzes.urls")),
    path("", RedirectView.as_view(pattern_name="dashboard", permanent=False)),
]

