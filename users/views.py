import json

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.http import require_GET, require_POST

from projects.models import Skill
from .forms import UserRegistrationForm, UserLoginForm, UserProfileForm, UserChangePasswordForm
from .models import User


def register_view(request):
    if request.user.is_authenticated:
        return redirect('/projects/list/')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('/projects/list/')
    else:
        form = UserRegistrationForm()

    return render(request, 'users/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('/projects/list/')

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('/projects/list/')
        else:
            form.add_error(None, 'Неверный имейл или пароль')
    else:
        form = UserLoginForm()

    return render(request, 'users/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('/projects/list/')


def user_detail_view(request, user_id):
    user_obj = User.objects.filter(id=user_id).first()
    if not user_obj:
        return redirect('/users/list/')
    return render(request, 'users/user-details.html', {'user': user_obj})


@login_required
def edit_profile_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect('users:user_detail', user_id=request.user.id)
    else:
        form = UserProfileForm(instance=request.user)

    return render(request, 'users/edit_profile.html', {'form': form})


@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = UserChangePasswordForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Пароль успешно изменён')
            return redirect('users:user_detail', user_id=request.user.id)
    else:
        form = UserChangePasswordForm(request.user)

    return render(request, 'users/change_password.html', {'form': form})


def participants_list_view(request):
    from projects.models import Skill

    users = User.objects.all().order_by('-created_at').prefetch_related('skills')
    all_skills = Skill.objects.all().order_by('name')

    skill_filter = request.GET.get('skill')
    active_skill = None

    if skill_filter:
        active_skill = skill_filter
        users = users.filter(skills__name__iexact=skill_filter)

    return render(request, 'users/participants.html', {
        'participants': users,
        'all_skills': all_skills,
        'active_skill': active_skill
    })


@require_GET
def skills_autocomplete(request):
    q = request.GET.get('q', '')
    if len(q) < 1:
        return JsonResponse([], safe=False)

    skills = Skill.objects.filter(name__istartswith=q).order_by('name')[:10]
    data = [{'id': skill.id, 'name': skill.name} for skill in skills]
    return JsonResponse(data, safe=False)


@require_POST
@login_required
def add_skill(request, user_id):
    user = User.objects.filter(id=user_id).first()
    if not user:
        return JsonResponse({'error': 'Пользователь не найден'}, status=404)

    data = json.loads(request.body)
    skill_id = data.get('skill_id')
    skill_name = data.get('name', '').strip()

    created = False
    added = False
    skill = None

    if skill_id:
        skill = Skill.objects.filter(id=skill_id).first()
        if not skill:
            return JsonResponse({'error': 'Навык не найден'}, status=404)
    # Если передан name — создаём новый
    elif skill_name:
        skill, created = Skill.objects.get_or_create(name=skill_name)

    if skill:
        if not user.skills.filter(id=skill.id).exists():
            user.skills.add(skill)
            added = True

    return JsonResponse({
        'skill_id': skill.id if skill else None,
        'created': created,
        'added': added
    })


@require_POST
@login_required
def remove_skill(request, user_id, skill_id):
    user = User.objects.filter(id=user_id).first()
    if not user:
        return JsonResponse({'error': 'Пользователь не найден'}, status=404)

    skill = Skill.objects.filter(id=skill_id).first()
    if not skill:
        return JsonResponse({'error': 'Навык не найден'}, status=404)

    if request.user.id != user.id:
        return JsonResponse({'error': 'Нет прав'}, status=403)

    if user.skills.filter(id=skill.id).exists():
        user.skills.remove(skill)

    skills_list = []
    for s in user.skills.all().order_by('name'):
        skills_list.append({
            'id': s.id,
            'name': s.name
        })

    return JsonResponse({
        'status': 'ok',
        'skills': skills_list,
        'has_skills': len(skills_list) > 0
    })
