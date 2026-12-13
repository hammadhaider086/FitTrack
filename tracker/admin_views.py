"""Staff-only platform management views for FitTrack."""
from datetime import date, datetime, time, timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, OuterRef, Q, Subquery
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import Profile
from .admin_forms import PlanManagementForm, AdminProfileForm
from .models import BMIRecord, CATEGORY_CHOICES, Feedback, Plan

User = get_user_model()


def member_users():
    return User.objects.filter(is_staff=False)


def staff_required(view_func):
    """Require authentication and staff status for every management endpoint."""
    @login_required
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapped


def normal_user_required(view_func):
    """Keep staff accounts out of personal fitness tracking pages."""
    @login_required
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if request.user.is_staff:
            return redirect('admin_dashboard')
        return view_func(request, *args, **kwargs)

    return wrapped


def latest_bmi_records():
    latest_id = BMIRecord.objects.filter(
        user_id=OuterRef('user_id'),
    ).order_by('-date', '-pk').values('pk')[:1]
    return BMIRecord.objects.filter(
        user__is_staff=False,
        pk=Subquery(latest_id),
    )


def bmi_category_counts():
    counts = {category: 0 for category, _label in CATEGORY_CHOICES}
    counts.update(dict(
        latest_bmi_records()
        .values('category')
        .annotate(total=Count('pk'))
        .values_list('category', 'total')
    ))
    return counts


def distribution_rows(counts, colors):
    total = sum(counts.values())
    return [
        {
            'label': label,
            'value': value,
            'percent': round(value * 100 / total, 1) if total else 0,
            'color': colors[index % len(colors)],
        }
        for index, (label, value) in enumerate(counts.items())
    ]


def paginate(request, queryset, per_page=20):
    page_obj = Paginator(queryset, per_page).get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)
    return page_obj, query_params.urlencode()


@staff_required
def dashboard(request):
    members = member_users()
    total_users = members.count()
    plans = Plan.objects.all()
    return render(request, 'admin_panel/dashboard.html', {
        'total_users': total_users,
        'active_users': members.filter(is_active=True).count(),
        'inactive_users': members.filter(is_active=False).count(),
        'diet_plan_count': plans.exclude(diet_plan='').count(),
        'workout_plan_count': plans.exclude(workout_plan='').count(),
        'feedback_count': Feedback.objects.count(),
        'pending_feedback_count': Feedback.objects.filter(is_reviewed=False).count(),
        'recent_users': members.order_by('-date_joined')[:6],
        'bmi_rows': distribution_rows(
            bmi_category_counts(),
            ['underweight', 'normal', 'overweight', 'obese'],
        ),
    })


@staff_required
def user_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    users = member_users().order_by('-date_joined')
    if query:
        for term in query.split():
            users = users.filter(
                Q(username__icontains=term)
                | Q(first_name__icontains=term)
                | Q(last_name__icontains=term)
                | Q(email__icontains=term)
            )
    if status == 'active':
        users = users.filter(is_active=True)
    elif status == 'inactive':
        users = users.filter(is_active=False)

    page_obj, filter_query = paginate(request, users)
    return render(request, 'admin_panel/user_list.html', {
        'users': page_obj,
        'page_obj': page_obj,
        'filter_query': filter_query,
        'query': query,
        'status': status,
        'total_matches': users.count(),
    })


@staff_required
def user_detail(request, user_id):
    target_user = get_object_or_404(User, pk=user_id, is_staff=False)
    return render(request, 'admin_panel/user_detail.html', {
        'managed_user': target_user,
        'profile': Profile.objects.filter(user=target_user).first(),
        'feedback_count': Feedback.objects.filter(user=target_user).count(),
        'workout_count': target_user.workoutlog_set.count(),
    })


@staff_required
@require_POST
def toggle_user_status(request, user_id):
    target_user = get_object_or_404(User, pk=user_id, is_staff=False)
    if target_user.pk == request.user.pk:
        messages.error(request, 'You cannot deactivate your own account.')
    else:
        target_user.is_active = not target_user.is_active
        target_user.save(update_fields=['is_active'])
        status = 'activated' if target_user.is_active else 'deactivated'
        messages.success(request, f'{target_user.username} has been {status}.')
    return redirect('admin_user_detail', user_id=target_user.pk)


@staff_required
@require_POST
def delete_user(request, user_id):
    target_user = get_object_or_404(User, pk=user_id, is_staff=False)
    if target_user.pk == request.user.pk:
        messages.error(request, 'You cannot delete your own account.')
    else:
        username = target_user.username
        target_user.delete()
        messages.success(request, f'{username} and their account data have been deleted.')
        return redirect('admin_users')
    return redirect('admin_user_detail', user_id=target_user.pk)


def _plan_list(request, kind):
    query = request.GET.get('q', '').strip()
    goal = request.GET.get('goal', '').strip()
    difficulty = request.GET.get('difficulty', '').strip()
    plans = Plan.objects.all()
    if kind == 'diet':
        plans = plans.exclude(diet_plan='')
    else:
        plans = plans.exclude(workout_plan='')
    if query:
        search_field = 'diet_plan' if kind == 'diet' else 'workout_plan'
        plans = plans.filter(Q(title__icontains=query) | Q(**{f'{search_field}__icontains': query}))
    if goal:
        plans = plans.filter(goal=goal)
    if difficulty and kind == 'workout':
        plans = plans.filter(workout_difficulty=difficulty)

    page_obj, filter_query = paginate(request, plans)
    return render(request, 'admin_panel/plan_list.html', {
        'plans': page_obj,
        'page_obj': page_obj,
        'filter_query': filter_query,
        'kind': kind,
        'query': query,
        'goal': goal,
        'difficulty': difficulty,
        'goal_choices': Profile.GOAL_CHOICES,
        'difficulty_choices': Plan.DIFFICULTY_CHOICES,
    })


@staff_required
def diet_plan_list(request):
    return _plan_list(request, 'diet')


@staff_required
def workout_plan_list(request):
    return _plan_list(request, 'workout')


@staff_required
def plan_form(request, plan_id=None):
    plan = get_object_or_404(Plan, pk=plan_id) if plan_id else None
    kind = request.POST.get('kind', request.GET.get('kind', 'diet'))
    if kind not in ('diet', 'workout'):
        kind = 'diet'

    if request.method == 'POST':
        form = PlanManagementForm(request.POST, instance=plan)
        if form.is_valid():
            saved_plan = form.save()
            messages.success(request, f'Plan "{saved_plan.title}" has been saved.')
            return redirect('admin_workout_plans' if kind == 'workout' else 'admin_diet_plans')
    else:
        form = PlanManagementForm(instance=plan)

    return render(request, 'admin_panel/plan_form.html', {
        'form': form,
        'plan': plan,
        'kind': kind,
    })


@staff_required
@require_POST
def delete_plan(request, plan_id):
    plan = get_object_or_404(Plan, pk=plan_id)
    kind = request.POST.get('kind', 'diet')
    title = plan.title
    plan.delete()
    messages.success(request, f'Plan "{title}" has been deleted.')
    return redirect('admin_workout_plans' if kind == 'workout' else 'admin_diet_plans')


@staff_required
def bmi_analytics(request):
    counts = bmi_category_counts()
    return render(request, 'admin_panel/bmi_analytics.html', {
        'bmi_rows': distribution_rows(
            counts,
            ['underweight', 'normal', 'overweight', 'obese'],
        ),
        'users_with_bmi': sum(counts.values()),
        'users_without_bmi': member_users().count() - sum(counts.values()),
    })


@staff_required
def feedback_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    feedback_items = Feedback.objects.select_related('user').all()
    if query:
        feedback_items = feedback_items.filter(
            Q(subject__icontains=query)
            | Q(message__icontains=query)
            | Q(user__username__icontains=query)
            | Q(user__email__icontains=query)
        )
    if status == 'reviewed':
        feedback_items = feedback_items.filter(is_reviewed=True)
    elif status == 'pending':
        feedback_items = feedback_items.filter(is_reviewed=False)

    page_obj, filter_query = paginate(request, feedback_items)
    return render(request, 'admin_panel/feedback_list.html', {
        'feedback_items': page_obj,
        'page_obj': page_obj,
        'filter_query': filter_query,
        'query': query,
        'status': status,
    })


@staff_required
def feedback_detail(request, feedback_id):
    return render(request, 'admin_panel/feedback_detail.html', {
        'feedback_item': get_object_or_404(
            Feedback.objects.select_related('user'),
            pk=feedback_id,
        ),
    })


@staff_required
@require_POST
def toggle_feedback_reviewed(request, feedback_id):
    item = get_object_or_404(Feedback, pk=feedback_id)
    item.is_reviewed = not item.is_reviewed
    item.save(update_fields=['is_reviewed'])
    label = 'reviewed' if item.is_reviewed else 'pending'
    messages.success(request, f'Feedback has been marked {label}.')
    return redirect('admin_feedback_detail', feedback_id=item.pk)


@staff_required
@require_POST
def delete_feedback(request, feedback_id):
    item = get_object_or_404(Feedback, pk=feedback_id)
    item.delete()
    messages.success(request, 'Feedback has been deleted.')
    return redirect('admin_feedback')


@staff_required
def reports(request):
    today = timezone.localdate()
    month_starts = []
    for offset in range(5, -1, -1):
        month_index = today.month - 1 - offset
        year = today.year + month_index // 12
        month = month_index % 12 + 1
        month_starts.append(date(year, month, 1))

    first_month = timezone.make_aware(datetime.combine(month_starts[0], time.min))
    registration_counts = {
        month.strftime('%Y-%m'): total
        for month, total in (
        member_users().filter(date_joined__gte=first_month, date_joined__lte=timezone.now())
        .annotate(month=TruncMonth('date_joined'))
        .values('month')
        .annotate(total=Count('pk'))
        .values_list('month', 'total')
        )
    }
    registrations = [
        {
            'label': month.strftime('%b %Y'),
            'value': registration_counts.get(month.strftime('%Y-%m'), 0),
        }
        for month in month_starts
    ]
    max_registrations = max((row['value'] for row in registrations), default=0)
    for row in registrations:
        row['percent'] = round(row['value'] * 100 / max_registrations) if max_registrations else 0

    goal_counts = dict(
        Profile.objects.filter(user__is_staff=False).exclude(fitness_goal='')
        .values('fitness_goal')
        .annotate(total=Count('pk'))
        .values_list('fitness_goal', 'total')
    )
    all_goal_counts = {
        label: goal_counts.get(value, 0)
        for value, label in Profile.GOAL_CHOICES
    }
    all_goal_counts['Not set'] = member_users().filter(
        Q(profile__isnull=True) | Q(profile__fitness_goal=''),
    ).count()

    difficulty_counts = dict(
        Plan.objects.values('workout_difficulty')
        .annotate(total=Count('pk'))
        .values_list('workout_difficulty', 'total')
    )
    all_difficulty_counts = {
        label: difficulty_counts.get(value, 0)
        for value, label in Plan.DIFFICULTY_CHOICES
    }
    plans_by_goal = list(
        Plan.objects.values('goal').annotate(total=Count('pk')).order_by('goal')
    )
    goal_labels = dict(Profile.GOAL_CHOICES)
    for row in plans_by_goal:
        row['goal_label'] = goal_labels.get(row['goal'], row['goal'])

    return render(request, 'admin_panel/reports.html', {
        'registrations': registrations,
        'recently_active_users': member_users().filter(
            last_login__gte=timezone.now() - timedelta(days=30),
        ).count(),
        'never_logged_in_users': member_users().filter(last_login__isnull=True).count(),
        'goal_rows': distribution_rows(
            all_goal_counts,
            ['emerald', 'gold', 'forest', 'muted'],
        ),
        'bmi_rows': distribution_rows(
            bmi_category_counts(),
            ['underweight', 'normal', 'overweight', 'obese'],
        ),
        'difficulty_rows': distribution_rows(
            all_difficulty_counts,
            ['emerald', 'gold', 'forest'],
        ),
        'plans_by_goal': plans_by_goal,
    })


@staff_required
def admin_profile(request):
    if request.method == 'POST':
        form = AdminProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your administrator profile has been updated.')
            return redirect('admin_profile')
    else:
        form = AdminProfileForm(instance=request.user)

    return render(request, 'admin_panel/profile.html', {'form': form})


@staff_required
def admin_password_change(request):
    view = PasswordChangeView.as_view(
        template_name='admin_panel/password_change.html',
        success_url=reverse_lazy('admin_profile'),
    )
    return view(request)
