"""
Command: python manage.py seed_demo

Creates a demo user with 8 weeks of BMI history and a workout streak,
so the dashboard and progress chart look complete during a presentation.

    Username: demo
    Password: FitTrack@2026

Run "python manage.py seed_plans" first, so the demo user also gets a plan.
"""
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Profile
from tracker.models import BMIRecord, WorkoutLog
from tracker.utils import calculate_bmi, get_bmi_category

HEIGHT = 170.0
# One weight per week, oldest first: a steady, realistic loss
WEIGHTS = [84.0, 83.1, 82.4, 81.9, 80.8, 80.2, 79.1, 78.5]


class Command(BaseCommand):
    help = 'Create a demo user with BMI history and a workout streak'

    def handle(self, *args, **options):
        # Start fresh: delete the old demo user if it exists (its records go with it)
        User.objects.filter(username='demo').delete()

        user = User.objects.create_user(
            username='demo',
            email='demo@fittrack.pk',
            password='FitTrack@2026',
            first_name='Ayesha',
        )
        Profile.objects.create(
            user=user,
            age=24,
            gender='Female',
            fitness_goal='weight_loss',
            target_weight=72.0,
        )

        now = timezone.now()
        number_of_weeks = len(WEIGHTS)

        for week, weight in enumerate(WEIGHTS):
            bmi = calculate_bmi(HEIGHT, weight)
            record = BMIRecord.objects.create(
                user=user,
                height_cm=HEIGHT,
                weight_kg=weight,
                bmi=bmi,
                category=get_bmi_category(bmi),
            )
            # The date is filled in automatically as "now", so we move it back in time
            weeks_ago = number_of_weeks - 1 - week
            record.date = now - timedelta(weeks=weeks_ago)
            record.save()

        # Workouts done on each of the last 5 days, but not today, so you can tick it live
        today = timezone.localdate()
        for days_ago in range(1, 6):
            WorkoutLog.objects.create(user=user, date=today - timedelta(days=days_ago))

        self.stdout.write(self.style.SUCCESS('Demo user ready. Log in with: demo / FitTrack@2026'))
