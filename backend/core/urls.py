from django.urls import path

from . import views

urlpatterns = [
    # auth & account
    path("auth/login", views.login),
    path("auth/signup", views.signup),
    path("auth/password-reset", views.password_reset),
    path("auth/logout", views.logout),
    path("auth/change-password", views.change_password),
    path("me", views.me),
    path("help", views.help_request),
    # student
    path("student/dashboard", views.student_dashboard),
    path("tasks", views.tasks),
    path("tasks/<int:pk>", views.task_detail),
    # questions (student + mentor)
    path("questions", views.questions),
    path("questions/<int:pk>", views.question_detail),
    path("questions/<int:pk>/reply", views.question_reply),
    # resource center (everyone; admins create)
    path("resources", views.resources),
    path("resources/<int:pk>", views.resource_detail),
    path("resources/<int:pk>/save", views.resource_save),
    # mentor
    path("mentor/dashboard", views.mentor_dashboard),
    path("mentor/students", views.mentor_student_list),
    path("mentor/students/<int:pk>", views.mentor_student_detail),
    path("mentor/students/<int:pk>/message", views.mentor_message_student),
    # admin
    path("admin/overview", views.admin_overview),
    path("admin/people", views.admin_people),
    path("admin/people/<int:pk>", views.admin_person),
    path("admin/people/<int:pk>/reset-password", views.admin_person_reset),
    path("admin/people/<int:pk>/deactivate", views.admin_person_deactivate),
    path("admin/unassigned", views.admin_unassigned),
    path("admin/mentors", views.admin_mentors),
    path("admin/assign", views.admin_assign),
    path("admin/tasks", views.admin_tasks),
    path("admin/tasks/<int:pk>", views.admin_task_detail),
]
