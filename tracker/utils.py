"""
The "brain" of FitTrack: plain Python functions with no HTML.

Keeping the logic here (instead of inside the views) makes it easy to read,
test and explain.
"""
from datetime import timedelta
import re

from django.utils import timezone

from accounts.models import get_profile
from .models import BMIRecord, Plan, WorkoutLog

# Allowed input ranges (also used by the BMI form)
MIN_HEIGHT, MAX_HEIGHT = 50, 250    # cm
MIN_WEIGHT, MAX_WEIGHT = 20, 300    # kg

# A short explanation shown on the result page for each category
EXPLANATIONS = {
    'Underweight': 'Your BMI is below 18.5. Focus on nutritious, calorie-rich meals and '
                   'strength training to build healthy weight.',
    'Normal': 'Your BMI is between 18.5 and 24.9, the healthy range. Keep it up with '
              'balanced meals and regular exercise.',
    'Overweight': 'Your BMI is between 25 and 29.9. A small calorie deficit, more protein '
                  'and regular cardio can help.',
    'Obese': 'Your BMI is 30 or higher. Start with low-impact exercise and smaller '
             'portions, and build the habit slowly.',
}

ACTIVITY_GUIDANCE = {
    'sedentary': 'Start at an easy pace and build up gradually. Choose low-impact options and take extra recovery if you need it.',
    'lightly_active': 'Keep most sessions at a comfortable, steady pace and increase effort gradually.',
    'moderately_active': 'Use a moderate effort for most sessions and keep the planned recovery days.',
    'very_active': 'You can use a challenging but controlled effort; keep recovery sessions easy.',
}

WORKOUT_LEVEL_GUIDANCE = {
    'beginner': 'Focus on comfortable effort, controlled movement, and extra rest whenever you need it.',
    'intermediate': 'Aim for a steady, moderately challenging effort while keeping each movement controlled.',
    'advanced': 'Use challenging but controlled effort, progress gradually, and keep recovery days restorative.',
}


def calculate_bmi(height_cm, weight_kg):
    """BMI = weight in kg divided by (height in metres) squared, rounded to 2 decimals."""
    height_m = height_cm / 100
    bmi = weight_kg / (height_m ** 2)
    return round(bmi, 2)


def get_bmi_category(bmi):
    """Turn a BMI number into one of the four categories."""
    if bmi < 18.5:
        return 'Underweight'
    elif bmi < 25:
        return 'Normal'
    elif bmi < 30:
        return 'Overweight'
    else:
        return 'Obese'


def get_explanation(category):
    """Return the explanation text for a category."""
    return EXPLANATIONS.get(category, '')


def healthy_weight_range(height_cm):
    """
    The weights that give a Normal BMI (18.5 to 24.9) for this height.

    We rearrange the BMI formula: weight = BMI x height_m squared
    Returns a tuple: (lowest healthy weight, highest healthy weight)
    """
    height_m = height_cm / 100
    lowest = round(18.5 * height_m ** 2, 1)
    highest = round(24.9 * height_m ** 2, 1)
    return lowest, highest


def get_plan_for_user(user):
    """
    Find the plan that matches the user's latest BMI, goal, and workout preferences.

    Returns a tuple: (plan, message)
      - if a plan is found: (the plan, None)
      - if not: (None, a message telling the user what to do)
    """
    profile = get_profile(user)
    latest = BMIRecord.objects.filter(user=user).first()   # newest record (see ordering)

    if latest is None:
        return None, 'Calculate your BMI first, so we know which plan fits you.'
    if not profile.fitness_goal:
        return None, 'Choose a fitness goal to unlock your plan.'
    if not profile.workout_days_per_week or not profile.activity_level:
        return None, 'Choose your workout frequency and activity level to personalize your plan.'
    if not profile.workout_difficulty:
        return None, 'Choose your workout level in your preferences to personalize your plan.'

    plan = Plan.objects.filter(goal=profile.fitness_goal, bmi_category=latest.category).first()
    if plan is None:
        return None, 'No plan has been added for your goal and BMI category yet. Please ask the admin.'

    return plan, None


def recommend_workout_schedule(workout_plan, days_per_week):
    """Fit the plan's sessions to the selected weekly frequency, keeping recovery days."""
    weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    workout_days = {
        3: [0, 2, 4],
        4: [0, 2, 4, 6],
        5: [0, 1, 3, 5, 6],
        7: list(range(7)),
    }
    session_slots = workout_days[days_per_week]
    source_days = split_lines(workout_plan)
    sessions = [
        day['details']
        for day in source_days
        if not re.search(r'\brest\b', day['details'], re.IGNORECASE)
        or re.search(r'\bactive rest\b', day['details'], re.IGNORECASE)
    ]

    sessions_to_schedule = min(len(sessions), days_per_week)
    if sessions_to_schedule == 1:
        selected_sessions = sessions[:1]
    elif sessions_to_schedule > 1:
        selected_sessions = [
            sessions[round(index * (len(sessions) - 1) / (sessions_to_schedule - 1))]
            for index in range(sessions_to_schedule)
        ]
    else:
        selected_sessions = []

    if len(selected_sessions) < days_per_week:
        selected_sessions.extend(
            ['Active recovery: Gentle stretching or an easy walk']
            * (days_per_week - len(selected_sessions))
        )

    scheduled_workouts = dict(zip(session_slots, selected_sessions))
    return [
        {
            'label': weekday,
            'details': scheduled_workouts.get(index, 'Rest and recovery'),
        }
        for index, weekday in enumerate(weekdays)
    ]


def split_workout_exercises(details):
    """Split a workout line into separate exercises for check-offs and video links."""
    parts = []
    for section in re.split(r'\s+\+\s+', details.strip()):
        grouped_exercises = re.search(r'\(([^()]*)\)', section)
        prefix = section[:grouped_exercises.start()].strip() if grouped_exercises else ''
        if (
            grouped_exercises
            and ',' in grouped_exercises.group(1)
            and re.search(r'\b(?:circuit|routine|resistance)\b', prefix, re.IGNORECASE)
        ):
            parts.extend(
                exercise.strip(' .;')
                for exercise in grouped_exercises.group(1).split(',')
                if exercise.strip(' .;')
            )
            continue

        current = []
        depth = 0
        for character in section:
            if character == ',' and depth == 0:
                item = ''.join(current).strip(' .;')
                if item:
                    parts.append(item)
                current = []
                continue
            if character == '(':
                depth += 1
            elif character == ')':
                depth = max(0, depth - 1)
            current.append(character)
        item = ''.join(current).strip(' .;')
        if item:
            parts.append(item)
    if parts:
        parts[0] = re.split(r'\s+-\s+', parts[0], maxsplit=1)[-1].strip()
    return [part for part in parts if part]


def split_lines(text):
    """
    Turn plan text into a list of dictionaries, one per line.

    "Breakfast: 2 eggs and chapati"  becomes  {'label': 'Breakfast', 'details': '2 eggs and chapati'}
    Used to show meals as cards and workout days as table rows.
    """
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if line == '':
            continue                       # skip empty lines
        if ':' in line:
            label, details = line.split(':', 1)   # split at the first colon only
            rows.append({'label': label.strip(), 'details': details.strip()})
        else:
            rows.append({'label': '', 'details': line})
    return rows


def calculate_streak(user):
    """
    Count how many days in a row the user has completed a workout.

    We start from today (or yesterday, if today is not done yet, so the streak
    is not lost in the morning) and walk backwards one day at a time.
    """
    done_dates = set(WorkoutLog.objects.filter(user=user).values_list('date', flat=True))

    day = timezone.localdate()
    if day not in done_dates:
        day = day - timedelta(days=1)

    streak = 0
    while day in done_dates:
        streak = streak + 1
        day = day - timedelta(days=1)
    return streak
