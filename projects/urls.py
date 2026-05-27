from django.urls import path

from . import views

urlpatterns = [
    path("list/", views.project_list_view, name="project_list"),
    path("<int:project_id>/", views.project_detail_view, name="project_detail"),
    path("create-project/", views.create_project_view, name="create_project"),
    path("<int:project_id>/edit/", views.edit_project_view, name="edit_project"),
    path(
        "<int:project_id>/complete/",
        views.complete_project_view,
        name="complete_project",
    ),
    path(
        "<int:project_id>/toggle-participate/",
        views.toggle_participate_view,
        name="toggle_participate",
    ),
    path(
        "skills/", views.project_skills_autocomplete, name="project_skills_autocomplete"
    ),
    path(
        "<int:project_id>/skills/add/",
        views.project_add_skill,
        name="project_add_skill",
    ),
    path(
        "<int:project_id>/skills/<int:skill_id>/remove/",
        views.project_remove_skill,
        name="project_remove_skill",
    ),
]
