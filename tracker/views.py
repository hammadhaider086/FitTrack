"""
Views for the tracker app.

Every view follows the same pattern:
  1. get data (from the database or the form)
  2. use the functions in utils.py if there is any calculation
  3. return render(request, 'page.html', {dictionary of data for the page})
"""
from datetime import date, timedelta
import re

from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from accounts.models import get_profile
from .admin_views import normal_user_required
from .forms import BMIForm, FeedbackForm, GoalForm, MealSelectionForm
from .models import (
    BMIRecord,
    MealOption,
    UserMealSelection,
    WorkoutExerciseLog,
    WorkoutLog,
)
from .utils import (
    calculate_bmi,
    calculate_streak,
    get_bmi_category,
    ACTIVITY_GUIDANCE,
    get_explanation,
    get_plan_for_user,
    healthy_weight_range,
    recommend_workout_schedule,
    split_workout_exercises,
    split_lines,
    WORKOUT_LEVEL_GUIDANCE,
)


def home(request):
    """The public landing page."""
    return render(request, 'home.html')


def _selected_week_date(request, today):
    """Read a bookmarkable day from the current week, defaulting to today."""
    raw_date = request.POST.get('day') if request.method == 'POST' else request.GET.get('day')
    try:
        selected_date = date.fromisoformat(raw_date or '')
    except ValueError:
        return today

    week_start = today - timedelta(days=today.weekday())
    return selected_date if week_start <= selected_date <= week_start + timedelta(days=6) else today


def _build_week_schedule(user, plan, profile, week_start, today):
    """Attach dates and saved check-offs to the user's seven-day schedule."""
    schedule = recommend_workout_schedule(plan.workout_plan, profile.workout_days_per_week)
    logs = WorkoutExerciseLog.objects.filter(
        user=user,
        date__gte=week_start,
        date__lte=today,
    )
    completed = {
        (log.date, log.day_label, log.exercise)
        for log in logs
    }

    for index, day in enumerate(schedule):
        day_date = week_start + timedelta(days=index)
        duration_match = re.search(r'\b(\d+)\s*(?:mins?|minutes)\b', day['details'], re.IGNORECASE)
        exercise_names = (
            []
            if day['details'] == 'Rest and recovery'
            else split_workout_exercises(day['details'])
        )
        day.update({
            'date': day_date,
            'date_key': day_date.isoformat(),
            'date_label': day_date.strftime('%b %d'),
            'short_label': day_date.strftime('%a'),
            'is_today': day_date == today,
            'is_recovery': day['details'] == 'Rest and recovery',
            'can_track': day_date <= today,
            'duration_label': f'{duration_match.group(1)} min' if duration_match else 'As scheduled',
            'exercises': [
                {
                    'name': exercise,
                    'display_name': re.sub(
                        r'\s+\d+\s*x\s*[\d-]+(?:s|sec)?(?:/[\w]+)?$',
                        '',
                        exercise,
                        flags=re.IGNORECASE,
                    ).strip(),
                    'prescription': (
                        match.group(0).strip()
                        if (match := re.search(
                            r'\b\d+\s*x\s*[\d-]+(?:s|sec)?(?:/[\w]+)?$',
                            exercise,
                            re.IGNORECASE,
                        ))
                        else 'As scheduled'
                    ),
                    'checked': (day_date, day['label'], exercise) in completed,
                    'can_track': day_date <= today,
                }
                for exercise in exercise_names
            ],
        })
        day['exercise_count'] = len(day['exercises'])
        day['completed_count'] = sum(item['checked'] for item in day['exercises'])
        day['completion_percent'] = (
            round(day['completed_count'] / day['exercise_count'] * 100)
            if day['exercise_count'] else 0
        )
    return schedule


@normal_user_required
def dashboard(request):
    """Compact overview of today's workout, meals, metrics, and weekly activity."""
    profile = get_profile(request.user)
    records = BMIRecord.objects.filter(user=request.user)
    latest = records.first()
    plan, plan_message = get_plan_for_user(request.user)
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())
    healthy_range = None
    kg_to_target = None
    if latest:
        healthy_range = healthy_weight_range(latest.height_cm)
        if profile.target_weight:
            kg_to_target = round(abs(latest.weight_kg - profile.target_weight), 1)

    days = []
    today_schedule = None
    meal_preview = []
    if plan:
        days = _build_week_schedule(request.user, plan, profile, week_start, today)
        today_schedule = days[today.weekday()]
        saved_meals = {
            selection.meal_type: selection.option
            for selection in UserMealSelection.objects.filter(
                user=request.user,
                plan=plan,
                date=today,
            ).select_related('option')
        }
        for meal_type, label in (
            ('breakfast', 'Breakfast'),
            ('lunch', 'Lunch'),
            ('dinner', 'Dinner'),
            ('snack', 'Snack'),
        ):
            option = saved_meals.get(meal_type) or plan.meal_options.filter(
                meal_type=meal_type,
            ).first()
            meal_preview.append({
                'type': meal_type,
                'label': label,
                'option': option,
                'selected': meal_type in saved_meals,
            })

    workout_logs = set(
        WorkoutLog.objects.filter(
            user=request.user,
            date__gte=week_start,
            date__lte=week_start + timedelta(days=6),
        ).values_list('date', flat=True)
    )
    exercise_activity = set(
        WorkoutExerciseLog.objects.filter(
            user=request.user,
            date__gte=week_start,
            date__lte=week_start + timedelta(days=6),
        ).values_list('date', flat=True)
    )
    weight_by_date = {}
    for record in BMIRecord.objects.filter(user=request.user, date__date__gte=week_start):
        local_date = timezone.localtime(record.date).date()
        if local_date <= today:
            weight_by_date[local_date] = record.weight_kg
    weight_values = list(weight_by_date.values())
    min_weight = min(weight_values) if weight_values else None
    max_weight = max(weight_values) if weight_values else None
    weekly_activity = []
    for index in range(7):
        day_date = week_start + timedelta(days=index)
        weight = weight_by_date.get(day_date)
        if weight is None or min_weight == max_weight:
            weight_height = 54 if weight is not None else 0
        else:
            weight_height = 24 + round((weight - min_weight) / (max_weight - min_weight) * 56)
        weekly_activity.append({
            'date': day_date,
            'label': day_date.strftime('%a'),
            'is_today': day_date == today,
            'has_workout': day_date in exercise_activity,
            'weight': weight,
            'weight_height': weight_height,
        })

    done_today = today in workout_logs
    today_exercises = today_schedule['exercises'][:5] if today_schedule else []
    total_exercises = today_schedule['exercise_count'] if today_schedule else 0
    completed_exercises = today_schedule['completed_count'] if today_schedule else 0

    return render(request, 'tracker/dashboard.html', {
        'profile': profile,
        'latest': latest,
        'total_records': records.count(),
        'plan': plan,
        'plan_message': plan_message,
        'meal_preview': meal_preview,
        'days': days,
        'today_schedule': today_schedule,
        'today': today,
        'today_name': today.strftime('%A'),
        'today_exercises': today_exercises,
        'today_exercise_count': total_exercises,
        'completed_today': completed_exercises,
        'completion_percent': today_schedule['completion_percent'] if today_schedule else 0,
        'weekly_activity': weekly_activity,
        'healthy_range': healthy_range,
        'kg_to_target': kg_to_target,
        'streak': calculate_streak(request.user),
        'done_today': done_today,
    })


@normal_user_required
def bmi_calculator(request):
    """Show the BMI form. When submitted: calculate, save a BMIRecord, show the result."""
    latest = BMIRecord.objects.filter(user=request.user).first()
    if request.method == 'POST':
        form = BMIForm(request.POST)
        if form.is_valid():
            height = form.cleaned_data['height_cm']
            weight = form.cleaned_data['weight_kg']
            bmi = calculate_bmi(height, weight)
            category = get_bmi_category(bmi)

            record = BMIRecord.objects.create(
                user=request.user,
                height_cm=height,
                weight_kg=weight,
                bmi=bmi,
                category=category,
            )
            return redirect('bmi_result', record_id=record.id)
    else:
        # Fill in the last height and weight, so the user only changes what's new
        if latest:
            form = BMIForm(initial={'height_cm': latest.height_cm, 'weight_value': latest.weight_kg})
        else:
            form = BMIForm()

    healthy_range = healthy_weight_range(latest.height_cm) if latest else None
    return render(request, 'tracker/bmi.html', {
        'form': form,
        'latest': latest,
        'healthy_range': healthy_range,
    })


@normal_user_required
def bmi_result(request, record_id):
    """Show one BMI result. user=request.user makes sure people only see their own."""
    record = get_object_or_404(BMIRecord, id=record_id, user=request.user)

    # Where the marker sits on the colour scale (BMI 15 = 0%, BMI 40 = 100%)
    position = (record.bmi - 15) / 25 * 100
    position = max(0, min(100, position))   # keep it between 0 and 100

    return render(request, 'tracker/bmi_result.html', {
        'record': record,
        'explanation': get_explanation(record.category),
        'healthy_range': healthy_weight_range(record.height_cm),
        'position': round(position, 1),
        'has_goal': bool(get_profile(request.user).fitness_goal),
    })


@normal_user_required
def goal_select(request):
    """Save the user's fitness goal, activity, weekly frequency, and workout level."""
    profile = get_profile(request.user)

    if request.method == 'POST':
        form = GoalForm(request.POST)
        if form.is_valid():
            profile.fitness_goal = form.cleaned_data['fitness_goal']
            profile.workout_days_per_week = int(form.cleaned_data['workout_days_per_week'])
            profile.activity_level = form.cleaned_data['activity_level']
            profile.workout_difficulty = form.cleaned_data['workout_difficulty']
            profile.save()
            messages.success(request, 'Your goal, workout level, and preferences have been saved.')
            return redirect('diet')
    else:
        form = GoalForm(initial={
            'fitness_goal': profile.fitness_goal,
            'workout_days_per_week': profile.workout_days_per_week or '3',
            'activity_level': profile.activity_level,
            'workout_difficulty': profile.workout_difficulty,
        })

    return render(request, 'tracker/goal.html', {'profile': profile, 'form': form})


@normal_user_required
def my_plan(request, section='diet'):
    """Show the selected diet or individually trackable weekly workout plan."""
    if request.method == 'POST' and section != 'diet':
        return redirect('workout')

    requested_with = request.headers.get('X-Requested-With', '').lower()
    accepted_types = request.headers.get('Accept', '').lower()
    wants_json = requested_with == 'xmlhttprequest' or 'application/json' in accepted_types
    plan, plan_message = get_plan_for_user(request.user)
    profile = get_profile(request.user)
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())
    selected_date = _selected_week_date(request, today)
    meal_groups = []
    days = []
    meal_selection_form = None
    selected_meal_calories = 0
    remaining_calories = None
    meals_eaten = 0
    workout_level_guidance = None
    meal_days = []
    if plan:
        meal_types = (
            ('breakfast', 'Breakfast'),
            ('lunch', 'Lunch'),
            ('dinner', 'Dinner'),
            ('snack', 'Snack'),
        )
        all_options = list(plan.meal_options.all())
        options_by_type = {
            meal_type: [option for option in all_options if option.meal_type == meal_type]
            for meal_type, _ in meal_types
        }
        selections_by_date = {}
        for selection in UserMealSelection.objects.filter(
            user=request.user,
            plan=plan,
            date__gte=week_start,
            date__lte=week_start + timedelta(days=6),
        ).select_related('option'):
            selections_by_date.setdefault(selection.date, {})[selection.meal_type] = selection.option

        saved_selections = selections_by_date.get(selected_date, {})
        meal_selection_form = MealSelectionForm(
            request.POST if request.method == 'POST' else None,
            plan=plan,
            initial_selections=saved_selections,
        )
        if request.method == 'POST' and meal_selection_form.is_valid():
            with transaction.atomic():
                for meal_type in ('breakfast', 'lunch', 'dinner', 'snack'):
                    option = meal_selection_form.cleaned_data[meal_type]
                    selection = UserMealSelection.objects.filter(
                        user=request.user,
                        plan=plan,
                        meal_type=meal_type,
                        date=selected_date,
                    )
                    if option is None:
                        selection.delete()
                    else:
                        UserMealSelection.objects.update_or_create(
                            user=request.user,
                            plan=plan,
                            meal_type=meal_type,
                            date=selected_date,
                            defaults={'option': option},
                        )
            if wants_json:
                selected_options = [
                    option for option in meal_selection_form.cleaned_data.values()
                    if option is not None
                ]
                calories = sum(option.calories or 0 for option in selected_options)
                return JsonResponse({
                    'ok': True,
                    'total_calories': calories,
                    'meals_chosen': len(selected_options),
                    'has_unknown_calories': any(
                        option.calories is None for option in selected_options
                    ),
                    'target_calories': plan.daily_calories,
                })
            messages.success(request, 'Your meal choices have been saved.')
            return redirect(f'{reverse("diet")}?day={selected_date.isoformat()}')
        elif request.method == 'POST':
            if wants_json:
                return JsonResponse({
                    'ok': False,
                    'errors': meal_selection_form.errors.get_json_data(),
                }, status=400)
            messages.error(request, 'Please choose valid meal options for the selected day.')

        for day_index in range(7):
            meal_date = week_start + timedelta(days=day_index)
            day_form = meal_selection_form if meal_date == selected_date else MealSelectionForm(
                plan=plan,
                initial_selections=selections_by_date.get(meal_date, {}),
            )
            selected_ids = {
                meal_type: str(day_form[meal_type].value() or '')
                for meal_type, _ in meal_types
            }
            day_groups = []
            selected_options = []
            for meal_type, title in meal_types:
                options = options_by_type[meal_type]
                selected_option = next(
                    (option for option in options if str(option.pk) == selected_ids[meal_type]),
                    None,
                )
                if selected_option:
                    selected_options.append(selected_option)
                day_groups.append({
                    'type': meal_type,
                    'title': title,
                    'options': options,
                    'selected_id': selected_ids[meal_type],
                    'selected_option': selected_option,
                    'preview_option': selected_option or (options[0] if options else None),
                })

            day_calories = sum(option.calories or 0 for option in selected_options)
            day_meals_eaten = len(selected_options)
            has_unknown_calories = any(option.calories is None for option in selected_options)
            remaining_calories = plan.daily_calories - day_calories
            meal_days.append({
                'date': meal_date,
                'date_key': meal_date.isoformat(),
                'date_label': meal_date.strftime('%b %d'),
                'short_label': meal_date.strftime('%a'),
                'is_today': meal_date == today,
                'groups': day_groups,
                'calories': day_calories,
                'meals_eaten': day_meals_eaten,
                'has_unknown_calories': has_unknown_calories,
                'calorie_percent': min(100, round(day_calories / plan.daily_calories * 100)),
                'remaining_calories': remaining_calories,
                'calories_over_target': abs(remaining_calories) if remaining_calories < 0 else 0,
            })

        selected_meal_day = meal_days[selected_date.weekday()]
        meal_groups = selected_meal_day['groups']
        selected_meal_calories = selected_meal_day['calories']
        meals_eaten = selected_meal_day['meals_eaten']
        if meals_eaten == 4:
            remaining_calories = selected_meal_day['remaining_calories']

        days = _build_week_schedule(request.user, plan, profile, week_start, today)
        activity_guidance = ACTIVITY_GUIDANCE[profile.activity_level]
        workout_level_guidance = WORKOUT_LEVEL_GUIDANCE[profile.workout_difficulty]
    else:
        activity_guidance = None

    selected_workout = days[selected_date.weekday()] if days else None
    selected_meal_day = meal_days[selected_date.weekday()] if meal_days else None
    weekly_planned = sum(
        day['exercise_count']
        for day in days
        if day['date'] <= today
    )
    weekly_completed = sum(
        day['completed_count']
        for day in days
        if day['date'] <= today
    )
    weekly_percent = min(100, round(weekly_completed / weekly_planned * 100)) if weekly_planned else 0
    return render(request, 'tracker/plan.html', {
        'plan': plan,
        'plan_message': plan_message,
        'active_section': section,
        'profile': profile,
        'meal_groups': meal_groups,
        'meal_selection_form': meal_selection_form,
        'meal_days': meal_days,
        'selected_meal_calories': selected_meal_calories,
        'remaining_calories': remaining_calories,
        'calories_over_target': abs(remaining_calories) if remaining_calories is not None and remaining_calories < 0 else 0,
        'days': days,
        'today': today,
        'selected_date': selected_date,
        'selected_day': selected_date.strftime('%A'),
        'selected_day_key': selected_date.isoformat(),
        'meals_eaten': meals_eaten,
        'meal_calorie_percent': selected_meal_day['calorie_percent'] if selected_meal_day else 0,
        'macros_available': False,
        'selected_workout': selected_workout,
        'weekly_planned': weekly_planned,
        'weekly_completed': weekly_completed,
        'weekly_percent': weekly_percent,
        'weekly_ring_offset': round(100 - weekly_percent),
        'activity_guidance': activity_guidance,
        'workout_level_guidance': workout_level_guidance,
        'today_name': today.strftime('%A'),
        'done_today': WorkoutLog.objects.filter(user=request.user, date=selected_date).exists(),
        'completed_today': selected_workout['completed_count'] if selected_workout else 0,
        'today_exercise_count': selected_workout['exercise_count'] if selected_workout else 0,
        'streak': calculate_streak(request.user),
    })


@normal_user_required
def toggle_exercise_done(request):
    """Record or undo a current-week exercise, validating it against the user's plan."""
    if request.method != 'POST':
        return redirect('workout')

    try:
        workout_date = date.fromisoformat(request.POST.get('date', ''))
    except ValueError:
        messages.error(request, 'That workout date is invalid.')
        return redirect('workout')

    exercise = request.POST.get('exercise', '').strip()
    day_label = request.POST.get('day', '')
    completed = request.POST.get('completed')
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())
    if workout_date < week_start or workout_date > today or completed not in {'0', '1'}:
        messages.error(request, 'You can only update exercises from this week that are due today or earlier.')
        return redirect('workout')

    plan, plan_message = get_plan_for_user(request.user)
    if not plan:
        messages.error(request, plan_message)
        return redirect('workout')

    profile = get_profile(request.user)
    scheduled_days = recommend_workout_schedule(plan.workout_plan, profile.workout_days_per_week)
    weekday_index = workout_date.weekday()
    scheduled_day = scheduled_days[weekday_index]
    valid_exercises = (
        split_workout_exercises(scheduled_day['details'])
        if scheduled_day['label'] == day_label
        else []
    )
    if exercise not in valid_exercises:
        messages.error(request, 'That exercise is not part of your scheduled workout.')
        return redirect('workout')

    log_filter = {
        'user': request.user,
        'date': workout_date,
        'day_label': day_label,
        'exercise': exercise,
    }
    if completed == '1':
        WorkoutExerciseLog.objects.get_or_create(**log_filter)
    else:
        WorkoutExerciseLog.objects.filter(**log_filter).delete()

    all_exercises_done = all(
        WorkoutExerciseLog.objects.filter(
            user=request.user,
            date=workout_date,
            day_label=day_label,
            exercise=scheduled_exercise,
        ).exists()
        for scheduled_exercise in valid_exercises
    )
    if all_exercises_done:
        WorkoutLog.objects.get_or_create(user=request.user, date=workout_date)
    else:
        WorkoutLog.objects.filter(user=request.user, date=workout_date).delete()

    requested_with = request.headers.get('X-Requested-With', '').lower()
    accepted_types = request.headers.get('Accept', '').lower()
    if requested_with == 'xmlhttprequest' or 'application/json' in accepted_types:
        week_schedule = _build_week_schedule(request.user, plan, profile, week_start, today)
        day_stats = week_schedule[weekday_index]
        completed_days = [day for day in week_schedule if day['date'] <= today]
        return JsonResponse({
            'ok': True,
            'completed': completed == '1',
            'day_done': day_stats['completed_count'],
            'day_total': day_stats['exercise_count'],
            'week_done': sum(day['completed_count'] for day in completed_days),
            'week_total': sum(day['exercise_count'] for day in completed_days),
        })

    if request.POST.get('next') == 'dashboard':
        return redirect('dashboard')
    return redirect(f'{reverse("workout")}?day={workout_date.isoformat()}#day-{day_label.lower()}')


@normal_user_required
def mark_workout_done(request):
    """Save today's workout as done (POST only), then go back to the page the user came from."""
    if request.method == 'POST':
        today = timezone.localdate()
        already_done = WorkoutLog.objects.filter(user=request.user, date=today).exists()
        if not already_done:
            WorkoutLog.objects.create(user=request.user, date=today)
            streak = calculate_streak(request.user)
            messages.success(request, f'Workout done! Your streak is now {streak} day(s).')

    # The button sends which page it was on; only allow our two pages
    if request.POST.get('next') == 'dashboard':
        return redirect('dashboard')
    return redirect('workout')


@normal_user_required
def progress(request):
    """Workout and BMI history with chart data."""
    records = BMIRecord.objects.filter(user=request.user)   # newest first, for the table
    exercise_logs = WorkoutExerciseLog.objects.filter(user=request.user).order_by(
        '-date', 'day_label', 'exercise'
    )
    exercise_history = []
    for log in exercise_logs:
        if not exercise_history or exercise_history[-1]['date'] != log.date:
            exercise_history.append({'date': log.date, 'entries': []})
        exercise_history[-1]['entries'].append(log)

    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())
    week_logs = exercise_logs.filter(date__gte=week_start, date__lte=today)

    plan, _ = get_plan_for_user(request.user)
    profile = get_profile(request.user)
    planned_exercises = set()
    if plan:
        schedule = recommend_workout_schedule(plan.workout_plan, profile.workout_days_per_week)
        for index, day in enumerate(schedule):
            workout_date = week_start + timedelta(days=index)
            if workout_date <= today and day['details'] != 'Rest and recovery':
                planned_exercises.update(
                    (workout_date, day['label'], exercise)
                    for exercise in split_workout_exercises(day['details'])
                )
    planned_this_week = len(planned_exercises)
    completed_this_week = sum(
        (log.date, log.day_label, log.exercise) in planned_exercises
        for log in week_logs
    )
    completion_percent = (
        min(100, round(completed_this_week / planned_this_week * 100))
        if planned_this_week else 0
    )

    # The chart reads left to right, so it needs the records oldest first
    oldest_first = list(records)
    oldest_first.reverse()

    chart_data = {
        'labels': [r.date.strftime('%d %b') for r in oldest_first],   # e.g. "28 Nov"
        'weights': [r.weight_kg for r in oldest_first],
        'bmis': [r.bmi for r in oldest_first],
    }

    # Change in weight since the very first record, e.g. -3.2
    weight_change = None
    if len(oldest_first) >= 2:
        weight_change = round(oldest_first[-1].weight_kg - oldest_first[0].weight_kg, 1)

    return render(request, 'tracker/progress.html', {
        'records': records,
        'chart_data': chart_data,
        'weight_change': weight_change,
        'total_exercises_completed': exercise_logs.count(),
        'exercise_history': exercise_history,
        'completed_this_week': completed_this_week,
        'planned_this_week': planned_this_week,
        'completion_percent': completion_percent,
    })


@normal_user_required
def delete_record(request, record_id):
    """Delete one of the user's own BMI records (POST only, for safety)."""
    record = get_object_or_404(BMIRecord, id=record_id, user=request.user)
    if request.method == 'POST':
        record.delete()
        messages.success(request, 'Record deleted.')
    return redirect('progress')


@normal_user_required
def feedback(request):
    """Feedback form with a star rating."""
    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)   # build the object but don't save yet...
            item.user = request.user         # ...because we still need to set the user
            item.save()
            messages.success(request, 'Thank you! Your feedback has been sent to the FitTrack team.')
            return redirect('dashboard')
    else:
        form = FeedbackForm()

    return render(request, 'tracker/feedback.html', {'form': form})


@normal_user_required
def recovery(request):
    """Wellness and rest guidance backed by the user's current workout schedule."""
    plan, _ = get_plan_for_user(request.user)
    profile = get_profile(request.user)
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())
    completed_this_week = WorkoutExerciseLog.objects.filter(
        user=request.user,
        date__gte=week_start,
        date__lte=today,
    ).count()
    return render(request, 'tracker/recovery.html', {
        'plan': plan,
        'profile': profile,
        'completed_this_week': completed_this_week,
        'today': today,
    })


def motivation(request):
    """Keep the former motivation URL as a redirect to the dashboard."""
    return redirect('dashboard')


@normal_user_required
def profile_settings(request):
    """Settings entry point that uses the existing profile management screen."""
    return redirect('profile')
