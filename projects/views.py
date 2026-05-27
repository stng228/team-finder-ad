import json
from http import HTTPStatus

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.http import require_GET, require_POST

from projects.models import Skill
from users.models import User
from .forms import ProjectForm
from .models import Project, PROJECT_STATUS_OPEN, PROJECT_STATUS_CLOSED
from .utils import get_sorted_participants

SKILLS_AUTOCOMPLETE_LIMIT = 10


def project_list_view(request):
    projects = Project.objects.filter(status=PROJECT_STATUS_OPEN).order_by(
        "-created_at"
    )
    return render(request, "projects/project_list.html", {"projects": projects})


def project_detail_view(request, project_id):
    project = Project.objects.filter(id=project_id).first()
    if not project:
        return render(request, "404.html", status=HTTPStatus.NOT_FOUND)
    participants = get_sorted_participants(project)
    return render(
        request,
        "projects/project-details.html",
        {"project": project, "participants": participants},
    )


@login_required
def create_project_view(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            project.participants.add(request.user)
            return redirect("projects:project_detail", project_id=project.id)
    else:
        form = ProjectForm()

    return render(
        request, "projects/create-project.html", {"form": form, "is_edit": False}
    )


@login_required
def edit_project_view(request, project_id):
    project = Project.objects.filter(id=project_id).first()
    if not project:
        return redirect("projects:project_list")

    if project.owner != request.user:
        return redirect("projects:project_detail", project_id=project.id)

    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            return redirect("projects:project_detail", project_id=project.id)
    else:
        form = ProjectForm(instance=project)

    return render(
        request, "projects/create-project.html", {"form": form, "is_edit": True}
    )


@login_required
def complete_project_view(request, project_id):
    project = Project.objects.filter(id=project_id).first()
    if not project:
        return JsonResponse(
            {"status": "error", "message": "Проект не найден"},
            status=HTTPStatus.NOT_FOUND,
        )

    if project.owner == request.user and project.status == PROJECT_STATUS_OPEN:
        project.status = PROJECT_STATUS_CLOSED
        project.save()
        return JsonResponse({"status": "ok", "project_status": PROJECT_STATUS_CLOSED})
    return JsonResponse({"status": "error"}, status=HTTPStatus.BAD_REQUEST)


@login_required
def toggle_participate_view(request, project_id):
    project = Project.objects.filter(id=project_id).first()
    if not project:
        return JsonResponse(
            {"status": "error", "message": "Проект не найден"},
            status=HTTPStatus.NOT_FOUND,
        )

    is_participant = project.participants.filter(id=request.user.id).exists()

    if is_participant:
        project.participants.remove(request.user)
        participant = None
        action = "removed"
    else:
        project.participants.add(request.user)
        participant = {
            "id": request.user.id,
            "name": f"{request.user.name} {request.user.surname}",
            "avatar": request.user.avatar.url if request.user.avatar else None,
            "is_owner": request.user.id == project.owner.id,
        }
        action = "added"

    participants_count = project.participants.count()
    participants = get_sorted_participants(project)

    participants_list = []
    for p in participants:
        participants_list.append(
            {
                "id": p.id,
                "name": f"{p.name} {p.surname}",
                "avatar": p.avatar.url if p.avatar else None,
                "is_owner": p.id == project.owner.id,
            }
        )

    return JsonResponse(
        {
            "status": "ok",
            "action": action,
            "participant": participant,
            "participants_count": participants_count,
            "participants": participants_list,
        }
    )


@require_GET
def project_skills_autocomplete(request):
    search_query = request.GET.get("q", "")
    if len(search_query) < 1:
        return JsonResponse([], safe=False)

    skills = Skill.objects.filter(name__istartswith=search_query).order_by("name")[
        :SKILLS_AUTOCOMPLETE_LIMIT
    ]
    data = [{"id": skill.id, "name": skill.name} for skill in skills]
    return JsonResponse(data, safe=False)


@require_POST
@login_required
def project_add_skill(request, project_id):
    user = User.objects.filter(id=project_id).first()
    if not user:
        return JsonResponse(
            {"error": "Пользователь не найден"}, status=HTTPStatus.NOT_FOUND
        )

    if request.user.id != user.id:
        return JsonResponse({"error": "Нет прав"}, status=HTTPStatus.FORBIDDEN)

    data = json.loads(request.body)
    skill_id = data.get("skill_id")
    skill_name = data.get("name", "").strip()

    created = False
    added = False
    skill = None

    if skill_id:
        skill = Skill.objects.filter(id=skill_id).first()
        if not skill:
            return JsonResponse(
                {"error": "Навык не найден"}, status=HTTPStatus.NOT_FOUND
            )
    elif skill_name:
        skill, created = Skill.objects.get_or_create(name=skill_name)

    if skill:
        if not user.skills.filter(id=skill.id).exists():
            user.skills.add(skill)
            added = True

    return JsonResponse(
        {"id": skill.id, "name": skill.name, "created": created, "added": added}
    )


@require_POST
@login_required
def project_remove_skill(request, project_id, skill_id):
    user = User.objects.filter(id=project_id).first()
    if not user:
        return JsonResponse(
            {"error": "Пользователь не найден"}, status=HTTPStatus.NOT_FOUND
        )

    skill = Skill.objects.filter(id=skill_id).first()
    if not skill:
        return JsonResponse({"error": "Навык не найден"}, status=HTTPStatus.NOT_FOUND)

    if request.user.id != user.id:
        return JsonResponse({"error": "Нет прав"}, status=HTTPStatus.FORBIDDEN)

    if user.skills.filter(id=skill.id).exists():
        user.skills.remove(skill)

    return JsonResponse({"status": "ok"})
