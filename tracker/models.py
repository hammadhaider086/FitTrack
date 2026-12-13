"""
Database tables for the tracker app.

Each class is one table. Each line inside it is one column.
"""
import re
from urllib.parse import parse_qs, urlparse

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from accounts.models import Profile

# The four BMI categories, used by BMIRecord and Plan
CATEGORY_CHOICES = [
    ('Underweight', 'Underweight'),
    ('Normal', 'Normal'),
    ('Overweight', 'Overweight'),
    ('Obese', 'Obese'),
]


def normalize_exercise_video_name(name):
    """Make prescribed exercise names match their curated video-catalog entry."""
    value = name.casefold().strip()
    value = re.sub(
        r'\(\s*\d+\s*(?:s|sec|mins?|minutes?)\s+\w+\s*/\s*'
        r'\d+\s*(?:s|sec|mins?|minutes?)\s+\w+\s*\)',
        '',
        value,
    )
    value = re.sub(r'\([^)]*(?:split into|continuous)[^)]*\)', '', value)
    value = re.sub(
        r'\b\d+\s*x\s*\d+(?:\s*[-/]\s*\d+)?'
        r'(?:\s*(?:s|sec|m|metres?|reps?))?(?:\s*/\s*(?:leg|side))?\b',
        ' ',
        value,
    )
    value = re.sub(r'\b\d+(?:\.\d+)?\s*(?:s|sec|secs|mins?|minutes?|m|metres?)\b', ' ', value)
    value = re.sub(r'\s+\d+$', '', value)
    value = re.sub(r'\s+\d+$', '', value)
    return ' '.join(re.findall(r'[a-z0-9]+', value))


class BMIRecord(models.Model):
    """One BMI check: the user's height, weight, BMI and category on a date."""

    # ForeignKey: one user can have MANY BMI records
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    height_cm = models.FloatField()
    weight_kg = models.FloatField()
    bmi = models.FloatField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']   # newest first ("-" means descending)

    def __str__(self):
        return f'{self.user.username}: BMI {self.bmi} ({self.category})'

    def badge_class(self):
        """CSS class for the coloured badge, e.g. 'badge-normal'. Used in templates."""
        return 'badge-' + self.category.lower()


class Plan(models.Model):
    """A diet and workout plan for one goal + BMI category (12 plans in total)."""

    DIFFICULTY_CHOICES = Profile.WORKOUT_DIFFICULTY_CHOICES

    title = models.CharField(max_length=150)
    goal = models.CharField(max_length=20, choices=Profile.GOAL_CHOICES)
    bmi_category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    diet_plan = models.TextField(help_text='One meal per line, e.g. "Breakfast: 2 eggs and chapati"')
    workout_plan = models.TextField(help_text='One day per line, e.g. "Monday: Squats 3x12"')
    workout_difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default='intermediate',
    )
    daily_calories = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)   # updated every time the plan is saved

    class Meta:
        # Only one plan may exist for each goal + category combination
        unique_together = ['goal', 'bmi_category']
        ordering = ['goal', 'bmi_category']

    def __str__(self):
        return self.title


class MealOption(models.Model):
    """One estimated-calorie meal choice belonging to a plan."""

    MEAL_CHOICES = [
        ('breakfast', 'Breakfast'),
        ('lunch', 'Lunch'),
        ('dinner', 'Dinner'),
        ('snack', 'Snack'),
    ]

    plan = models.ForeignKey(Plan, on_delete=models.CASCADE, related_name='meal_options')
    meal_type = models.CharField(max_length=10, choices=MEAL_CHOICES)
    title = models.CharField(max_length=100)
    description = models.TextField()
    calories = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text='Estimated calories per serving; leave blank when unknown',
    )
    position = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ['meal_type', 'position']
        unique_together = ['plan', 'meal_type', 'position']

    def __str__(self):
        return f'{self.get_meal_type_display()}: {self.title} ({self.calories} kcal)'


class UserMealSelection(models.Model):
    """The user's selected meal option for one meal on a plan date."""

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    plan = models.ForeignKey(Plan, on_delete=models.CASCADE)
    meal_type = models.CharField(max_length=10, choices=MealOption.MEAL_CHOICES)
    date = models.DateField(default=timezone.localdate)
    option = models.ForeignKey(MealOption, on_delete=models.CASCADE)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'plan', 'meal_type', 'date']

    def __str__(self):
        return f'{self.user.username}: {self.option}'


class WorkoutLog(models.Model):
    """Saved when a user marks a day's workout as done. Used for the streak."""

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField()

    class Meta:
        unique_together = ['user', 'date']   # a user can tick off each day only once
        ordering = ['-date']

    def __str__(self):
        return f'{self.user.username} worked out on {self.date}'


class WorkoutExerciseLog(models.Model):
    """An individual exercise the user completed on a date."""

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField()
    day_label = models.CharField(max_length=10)
    exercise = models.CharField(max_length=200)
    completed_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', 'day_label', 'exercise']
        unique_together = ['user', 'date', 'day_label', 'exercise']

    def __str__(self):
        return f'{self.user.username}: {self.exercise} on {self.date}'


class ExerciseVideo(models.Model):
    """A curated, direct YouTube tutorial for an exercise name."""

    exercise_name = models.CharField(max_length=200)
    exercise_key = models.CharField(max_length=200, unique=True, editable=False)
    video_url = models.URLField(max_length=300)

    class Meta:
        ordering = ['exercise_name']

    def clean(self):
        parsed_url = urlparse(self.video_url)
        host = (parsed_url.hostname or '').lower()
        video_id = ''

        if host == 'youtu.be':
            video_id = parsed_url.path.strip('/')
        elif host in {'youtube.com', 'www.youtube.com', 'm.youtube.com'}:
            path_parts = parsed_url.path.strip('/').split('/')
            if parsed_url.path == '/watch':
                video_id = parse_qs(parsed_url.query).get('v', [''])[0]
            elif len(path_parts) == 2 and path_parts[0] in {'embed', 'shorts'}:
                video_id = path_parts[1]

        if not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
            raise ValidationError({
                'video_url': 'Enter a direct YouTube video URL, not a search or channel URL.'
            })

    def save(self, *args, **kwargs):
        self.exercise_key = normalize_exercise_video_name(self.exercise_name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.exercise_name


class Feedback(models.Model):
    """A message and star rating that a user sends about FitTrack."""

    RATING_CHOICES = [
        (1, '1 star'),
        (2, '2 stars'),
        (3, '3 stars'),
        (4, '4 stars'),
        (5, '5 stars'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    subject = models.CharField(max_length=150, blank=True, default='')
    message = models.TextField(blank=True)
    rating = models.PositiveIntegerField(choices=RATING_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    is_reviewed = models.BooleanField(default=False)   # the admin ticks this after reading

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        subject = self.subject or 'Feedback'
        return f'{subject} ({self.rating}/5) by {self.user.username}'
