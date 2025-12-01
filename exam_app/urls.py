from django.urls import path
from . import views

urlpatterns = [
    path("", views.overview, name="overview"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),

    path("exam/<int:exam_id>/start/", views.exam_start, name="exam_start"),
    path("exam/<int:exam_id>/write/", views.exam_write, name="exam_write"),
    path("exam/<int:exam_id>/finish/", views.exam_finish, name="exam_finish"),

    path("result/<int:exam_id>/", views.result_view, name="result"),

    path("proctor-api/", views.proctor_api, name="proctor_api"),
]
