from datetime import timedelta
from io import StringIO
import json
from pathlib import Path

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from .forms import FeedbackForm
from .models import (
    BMIRecord,
    ExerciseVideo,
    Feedback,
    MealOption,
    Plan,
    UserMealSelection,
    WorkoutExerciseLog,
    WorkoutLog,
)
from .utils import recommend_workout_schedule, split_workout_exercises


class AdminPanelAccessTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='platform-admin',
            password='StrongPass!234',
            is_staff=True,
        )
        self.member = User.objects.create_user(
            username='fit-member',
            password='StrongPass!234',
            email='member@example.com',
            first_name='Amina',
            last_name='Khan',
        )
        Profile.objects.create(
            user=self.member,
            fitness_goal='maintenance',
            age=30,
        )
        self.plan = Plan.objects.create(
            title='Maintenance plan',
            goal='maintenance',
            bmi_category='Normal',
            diet_plan='Breakfast: Eggs',
            workout_plan='Monday: Walk',
            workout_difficulty='beginner',
            daily_calories=2000,
        )
        self.feedback = Feedback.objects.create(
            user=self.member,
            subject='Useful plan',
            message='The plan is easy to follow.',
            rating=5,
        )

    def test_staff_gets_platform_dashboard_and_separate_navigation(self):
        BMIRecord.objects.create(
            user=self.member,
            height_cm=170,
            weight_kg=72,
            bmi=24.9,
            category='Normal',
        )
        self.client.force_login(self.admin)

        response = self.client.get(reverse('dashboard'), follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'admin_panel/dashboard.html')
        self.assertContains(response, 'Registered users')
        self.assertContains(response, 'Diet plans')
        self.assertContains(response, 'BMI Analytics')
        self.assertNotContains(response, "Log today's weight")
        self.assertNotContains(response, 'My Plan')
        self.assertContains(response, reverse('admin_users'))
        self.assertContains(response, 'data-page="admin"')
        self.assertContains(response, 'class="admin-panel-page"')
        self.assertContains(response, 'css/admin.css?v=20261213-admin')

    def test_django_admin_uses_fittrack_theme(self):
        self.admin.is_superuser = True
        self.admin.save(update_fields=['is_superuser'])
        self.client.force_login(self.admin)

        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'fittrack-django-admin')
        self.assertContains(response, 'css/admin.css?v=20261213-admin')
        self.assertContains(response, 'Platform dashboard')

    def test_dashboard_statistics_use_member_records_and_latest_bmi(self):
        inactive_member = User.objects.create_user(
            username='inactive-member',
            password='StrongPass!234',
            is_active=False,
        )
        BMIRecord.objects.create(
            user=self.member,
            height_cm=170,
            weight_kg=55,
            bmi=19.0,
            category='Underweight',
        )
        BMIRecord.objects.create(
            user=self.member,
            height_cm=170,
            weight_kg=72,
            bmi=24.9,
            category='Normal',
        )
        self.client.force_login(self.admin)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.context['total_users'], 2)
        self.assertEqual(response.context['active_users'], 1)
        self.assertEqual(response.context['inactive_users'], 1)
        counts = {row['label']: row['value'] for row in response.context['bmi_rows']}
        self.assertEqual(counts['Underweight'], 0)
        self.assertEqual(counts['Normal'], 1)
        self.assertEqual(counts['Overweight'], 0)
        inactive_member.refresh_from_db()
        self.assertFalse(inactive_member.is_active)

    def test_normal_dashboard_keeps_personal_fitness_features(self):
        self.client.force_login(self.member)

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'tracker/dashboard.html')
        self.assertContains(response, 'Check my BMI')
        self.assertContains(response, 'Diet')
        self.assertContains(response, 'Workout')
        self.assertContains(response, f'href="{reverse("diet")}"')
        self.assertContains(response, f'href="{reverse("plan")}"')
        self.assertContains(response, f'href="{reverse("workout")}"')
        self.assertContains(response, f'href="{reverse("profile")}"')
        self.assertContains(response, f'href="{reverse("bmi")}"')
        self.assertContains(response, f'href="{reverse("goal")}"')
        self.assertContains(response, 'Diet plan')
        self.assertContains(response, 'Workout plan')
        self.assertContains(response, self.member.username)
        self.assertNotContains(response, 'Latest BMI')
        self.assertNotContains(response, 'Daily target')
        self.assertNotContains(response, 'Weekly progress')
        self.assertNotContains(response, f'href="{reverse("settings")}"')
        self.assertNotContains(response, f'href="{reverse("motivation")}"')
        self.assertNotContains(response, 'theme-toggle')

    def test_motivation_url_redirects_to_dashboard(self):
        self.client.force_login(self.member)

        response = self.client.get(reverse('motivation'))

        self.assertRedirects(response, reverse('dashboard'))

    def test_non_staff_cannot_open_admin_pages_or_mutate_records(self):
        self.client.force_login(self.member)
        admin_urls = [
            reverse('admin_dashboard'),
            reverse('admin_users'),
            reverse('admin_user_detail', args=[self.member.pk]),
            reverse('admin_diet_plans'),
            reverse('admin_workout_plans'),
            reverse('admin_bmi_analytics'),
            reverse('admin_feedback'),
            reverse('admin_feedback_detail', args=[self.feedback.pk]),
            reverse('admin_reports'),
            reverse('admin_profile'),
        ]

        for url in admin_urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

        response = self.client.post(reverse('admin_user_status', args=[self.member.pk]))
        self.assertEqual(response.status_code, 403)
        self.member.refresh_from_db()
        self.assertTrue(self.member.is_active)

    def test_staff_is_redirected_away_from_personal_tracking_pages(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse('bmi'))

        self.assertRedirects(response, reverse('admin_dashboard'))
        response = self.client.get(reverse('profile'))
        self.assertRedirects(response, reverse('admin_profile'))

    def test_member_cannot_open_another_members_bmi_result(self):
        other_member = User.objects.create_user(
            username='another-member',
            password='StrongPass!234',
        )
        record = BMIRecord.objects.create(
            user=self.member,
            height_cm=170,
            weight_kg=72,
            bmi=24.9,
            category='Normal',
        )
        self.client.force_login(other_member)

        response = self.client.get(reverse('bmi_result', args=[record.pk]))

        self.assertEqual(response.status_code, 404)

    def test_user_management_search_and_status_actions(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse('admin_users'), {'q': 'Amina Khan', 'status': 'active'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Amina Khan')
        self.assertNotContains(response, 'platform-admin')

        response = self.client.post(reverse('admin_user_status', args=[self.member.pk]))
        self.assertRedirects(response, reverse('admin_user_detail', args=[self.member.pk]))
        self.member.refresh_from_db()
        self.assertFalse(self.member.is_active)
    def test_admin_can_manage_plans_and_feedback_using_post(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse('admin_feedback_review', args=[self.feedback.pk]),
        )
        self.assertRedirects(response, reverse('admin_feedback_detail', args=[self.feedback.pk]))
        self.feedback.refresh_from_db()
        self.assertTrue(self.feedback.is_reviewed)

        response = self.client.post(
            reverse('admin_plan_edit', args=[self.plan.pk]) + '?kind=workout',
            {
                'kind': 'workout',
                'title': self.plan.title,
                'goal': self.plan.goal,
                'bmi_category': self.plan.bmi_category,
                'diet_plan': self.plan.diet_plan,
                'workout_plan': 'Monday: Strength circuit',
                'workout_difficulty': 'advanced',
                'daily_calories': self.plan.daily_calories,
            },
        )
        self.assertRedirects(response, reverse('admin_workout_plans'))
        self.plan.refresh_from_db()
        self.assertEqual(self.plan.workout_difficulty, 'advanced')
        self.assertEqual(self.plan.workout_plan, 'Monday: Strength circuit')

    def test_anonymous_users_are_sent_to_login_before_admin_pages(self):
        response = self.client.get(reverse('admin_dashboard'))

        self.assertRedirects(
            response,
            f'{reverse("login")}?next={reverse("admin_dashboard")}',
        )

    def test_staff_management_pages_render(self):
        self.client.force_login(self.admin)
        urls = [
            reverse('admin_dashboard'),
            reverse('admin_users'),
            reverse('admin_user_detail', args=[self.member.pk]),
            reverse('admin_diet_plans'),
            reverse('admin_workout_plans'),
            reverse('admin_plan_add') + '?kind=workout',
            reverse('admin_plan_edit', args=[self.plan.pk]) + '?kind=diet',
            reverse('admin_bmi_analytics'),
            reverse('admin_feedback'),
            reverse('admin_feedback_detail', args=[self.feedback.pk]),
            reverse('admin_reports'),
            reverse('admin_profile'),
            reverse('admin_password_change'),
        ]

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_admin_post_actions_require_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        status_url = reverse('admin_user_status', args=[self.member.pk])

        self.assertEqual(client.post(status_url).status_code, 403)
        client.get(reverse('admin_user_detail', args=[self.member.pk]))
        csrf_token = client.cookies['csrftoken'].value
        response = client.post(status_url, HTTP_X_CSRFTOKEN=csrf_token)

        self.assertRedirects(response, reverse('admin_user_detail', args=[self.member.pk]))
        self.member.refresh_from_db()
        self.assertFalse(self.member.is_active)


class BMIMeasurementUnitTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='bmi-member', password='StrongPass!234')
        self.client.force_login(self.user)

    def test_imperial_measurements_are_saved_in_canonical_units(self):
        response = self.client.post(reverse('bmi'), {
            'height_unit': 'imperial',
            'height_cm': '',
            'height_feet': '5',
            'height_inches': '10',
            'weight_unit': 'lb',
            'weight_value': '154.3235834',
        })

        self.assertEqual(response.status_code, 302)
        record = BMIRecord.objects.get(user=self.user)
        self.assertAlmostEqual(record.height_cm, 177.8, places=5)
        self.assertAlmostEqual(record.weight_kg, 70, places=5)

    def test_measurements_outside_supported_range_are_rejected(self):
        response = self.client.post(reverse('bmi'), {
            'height_unit': 'imperial',
            'height_cm': '',
            'height_feet': '8',
            'height_inches': '3',
            'weight_unit': 'kg',
            'weight_value': '70',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(BMIRecord.objects.filter(user=self.user).count(), 0)
        self.assertContains(response, 'Height must be between 50 and 250 cm.')
        self.assertContains(response, 'data-bmi-bound="true"')

    def test_bmi_form_renders_separate_unit_controls(self):
        response = self.client.get(reverse('bmi'))

        self.assertContains(response, 'ft &amp; in')
        self.assertContains(response, 'id="bmi-height-imperial-control" hidden')
        self.assertContains(response, 'id_weight_unit')
        self.assertContains(response, 'data-bmi-bound="false"')

    def test_bmi_page_shows_height_based_range_and_category_table(self):
        BMIRecord.objects.create(
            user=self.user,
            height_cm=170,
            weight_kg=72,
            bmi=24.9,
            category='Normal',
        )

        response = self.client.get(reverse('bmi'))

        self.assertContains(response, 'At your last saved height of 170.0 cm')
        self.assertContains(response, '53.5–72.0 kg')
        self.assertContains(response, '<caption>BMI categories</caption>', html=True)


class FeedbackFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='feedback-member', password='StrongPass!234')
        self.client.force_login(self.user)

    def test_feedback_subject_is_removed_and_message_is_optional(self):
        form = FeedbackForm(data={'rating': 5})

        self.assertEqual(list(form.fields), ['message', 'rating'])
        self.assertTrue(form.is_valid(), form.errors)

        response = self.client.post(reverse('feedback'), {'rating': 5})

        self.assertRedirects(response, reverse('dashboard'))
        feedback = Feedback.objects.get(user=self.user)
        self.assertEqual(feedback.subject, '')
        self.assertEqual(feedback.message, '')

    def test_feedback_page_does_not_render_subject(self):
        response = self.client.get(reverse('feedback'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Subject')
        self.assertContains(response, 'Optional')


class WorkoutPreferenceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='workout-member', password='StrongPass!234')
        self.profile = Profile.objects.create(
            user=self.user,
            fitness_goal='maintenance',
            workout_difficulty='beginner',
        )
        BMIRecord.objects.create(
            user=self.user,
            height_cm=170,
            weight_kg=72,
            bmi=24.9,
            category='Normal',
        )
        self.plan = Plan.objects.create(
            title='Maintenance plan',
            goal='maintenance',
            bmi_category='Normal',
            diet_plan='Breakfast: Eggs',
            workout_plan=(
                'Monday: Full-body strength\n'
                'Tuesday: Walk\n'
                'Wednesday: Mobility\n'
                'Thursday: Strength\n'
                'Friday: Cycling\n'
                'Saturday: Core\n'
                'Sunday: Rest day'
            ),
            daily_calories=2000,
        )
        for meal_type in ('breakfast', 'lunch', 'dinner', 'snack'):
            for position in range(1, 4):
                MealOption.objects.create(
                    plan=self.plan,
                    meal_type=meal_type,
                    title=f'{meal_type.title()} option {position}',
                    description=f'Balanced serving {position}.',
                    calories=400 + position * 25 if meal_type != 'snack' else None,
                    position=position,
                )
        self.client.force_login(self.user)

    def test_goal_page_collects_and_saves_weekly_frequency_and_activity_level(self):
        response = self.client.get(reverse('goal'))

        self.assertContains(response, '3 days a week')
        self.assertContains(response, '7 days a week')
        self.assertNotContains(response, 'Select workout days')
        self.assertNotContains(response, 'Select your activity level')
        self.assertNotContains(response, 'Select your workout level')
        self.assertContains(response, 'Beginner')
        self.assertContains(response, 'Intermediate')
        self.assertContains(response, 'Advanced')
        self.assertContains(response, 'id_workout_days_per_week')
        self.assertNotContains(response, 'type="radio" name="workout_days_per_week"')
        self.assertContains(response, '/static/css/style.css?v=fittrack-bmi-recovery-profile-1')
        self.assertContains(response, 'Sedentary')
        self.assertContains(response, 'Very active')
        self.assertEqual(response.context['form']['workout_days_per_week'].value(), '3')

        response = self.client.post(reverse('goal'), {
            'fitness_goal': 'maintenance',
            'workout_days_per_week': '4',
            'activity_level': 'lightly_active',
            'workout_difficulty': 'advanced',
        })

        self.assertRedirects(response, reverse('diet'))
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.workout_days_per_week, 4)
        self.assertEqual(self.profile.activity_level, 'lightly_active')
        self.assertEqual(self.profile.workout_difficulty, 'advanced')
        response = self.client.get(reverse('goal'))
        self.assertEqual(response.context['form']['workout_days_per_week'].value(), 4)
        self.assertEqual(response.context['form']['workout_difficulty'].value(), 'advanced')

    def test_goal_page_requires_a_workout_level(self):
        self.profile.workout_difficulty = ''
        self.profile.save()

        response = self.client.post(reverse('goal'), {
            'fitness_goal': 'maintenance',
            'workout_days_per_week': '3',
            'activity_level': 'lightly_active',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please choose a goal, workout frequency, activity level, and workout level.')
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.workout_difficulty, '')

    def test_plan_requires_workout_preferences_and_uses_requested_frequency(self):
        self.profile.workout_days_per_week = None
        self.profile.activity_level = ''
        self.profile.workout_difficulty = ''
        self.profile.save()
        response = self.client.get(reverse('plan'))
        self.assertContains(response, 'Choose your workout frequency and activity level')

        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'sedentary'
        self.profile.save()
        response = self.client.get(reverse('plan'))
        self.assertContains(response, 'Choose your workout level in your preferences')

        self.profile.workout_difficulty = 'beginner'
        self.profile.save()

        response = self.client.get(reverse('plan'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'My Plan')
        self.assertContains(response, 'my-plan-overview')
        self.assertContains(response, 'Meals')
        self.assertNotContains(response, 'YOUR TRAINING WEEK')
        self.assertEqual(response.context['active_section'], 'diet')

        workout_response = self.client.get(reverse('workout'))
        self.assertContains(workout_response, 'YOUR TRAINING WEEK')
        self.assertNotContains(workout_response, "Today's meals")
        self.assertEqual(workout_response.context['active_section'], 'workout')
        self.assertContains(response, 'my-plan-meals')
        self.assertContains(workout_response, 'exercise-check-button')
        self.assertContains(workout_response, 'recovery-card')
        self.assertEqual(len(workout_response.context['days']), 7)
        self.assertIn('exercise_count', workout_response.context['days'][0])
        self.assertIn('completion_percent', workout_response.context['days'][0])
        self.assertEqual(
            sum(day['details'] != 'Rest and recovery' for day in workout_response.context['days']),
            3,
        )

    def test_plan_alias_opens_diet_and_workout_has_its_own_page(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()

        overview_response = self.client.get(reverse('plan'))
        self.assertEqual(overview_response.status_code, 200)
        self.assertTemplateUsed(overview_response, 'tracker/plan.html')
        self.assertContains(overview_response, 'My Plan')
        self.assertContains(overview_response, 'my-plan-overview')
        self.assertNotContains(overview_response, "Today's meals")

        diet_response = self.client.get(reverse('diet'))
        self.assertEqual(diet_response.status_code, 200)
        self.assertTemplateUsed(diet_response, 'tracker/plan.html')
        self.assertContains(diet_response, "Today's meals")
        self.assertContains(diet_response, 'meal-card-breakfast')
        self.assertNotContains(diet_response, 'my-plan-overview')

        workout_response = self.client.get(reverse('workout'))
        self.assertEqual(workout_response.status_code, 200)
        self.assertTemplateUsed(workout_response, 'tracker/plan.html')
        self.assertContains(workout_response, 'YOUR TRAINING WEEK')
        self.assertNotContains(workout_response, "Today's meals")

    def test_progress_has_two_charts_and_groups_completed_exercises_by_date(self):
        today = timezone.localdate()
        WorkoutExerciseLog.objects.create(
            user=self.user, date=today, day_label='Monday', exercise='Squats 3x10'
        )
        WorkoutExerciseLog.objects.create(
            user=self.user, date=today, day_label='Monday', exercise='Push-ups 3x8'
        )
        WorkoutExerciseLog.objects.create(
            user=self.user,
            date=today - timedelta(days=1),
            day_label='Sunday',
            exercise='Plank 3x30s',
        )

        response = self.client.get(reverse('progress'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Weight trend')
        self.assertContains(response, 'BMI trend')
        self.assertContains(response, 'Completed workouts by date')
        self.assertContains(response, 'Squats 3x10')
        self.assertContains(response, 'Push-ups 3x8')
        self.assertContains(response, 'Plank 3x30s')
        self.assertEqual(len(response.context['exercise_history']), 2)
        self.assertEqual(len(response.context['exercise_history'][0]['entries']), 2)
        html = response.content.decode()
        self.assertEqual(html.count('id="weight-chart"'), 1)
        self.assertEqual(html.count('id="bmi-chart"'), 1)

    def test_dashboard_shows_only_stats_and_meals_backed_by_current_data(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Latest BMI')
        self.assertContains(response, 'Healthy weight range at 170.0 cm:')
        self.assertContains(response, 'Daily target')
        self.assertContains(response, '2000 <small>kcal</small>')
        self.assertContains(response, "Today's meals")
        self.assertContains(response, 'Suggested')
        self.assertNotContains(response, 'Meal option unavailable')
        self.assertNotContains(response, '— kcal')

    def test_recovery_page_shows_peaceful_illustration(self):
        response = self.client.get(reverse('recovery'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'img/recovery-calm.svg')
        self.assertContains(response, 'A quiet teal lakeside landscape')

    def test_profile_page_uses_account_header_and_page_accent(self):
        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-page="profile"')
        self.assertContains(response, 'class="page-header profile-page-header"')
        self.assertContains(response, 'Back to dashboard')

    def test_workout_uses_local_demo_mapping_and_bookmarkable_day_selector(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()
        self.plan.workout_plan = 'Monday: Squats 3x10 + Unlisted movement'
        self.plan.save()
        monday = timezone.localdate() - timedelta(days=timezone.localdate().weekday())

        response = self.client.get(reverse('workout'), {'day': monday.isoformat()})

        self.assertEqual(response.context['selected_day_key'], monday.isoformat())
        self.assertContains(response, 'data-exercise-media-url="/static/data/exercise_media.json"')
        self.assertContains(response, 'data-exercise-videos-url="/static/data/exercise_videos.json"')
        self.assertContains(response, 'data-day-link="' + monday.isoformat() + '"')
        self.assertContains(response, 'data-open-exercise')
        self.assertContains(response, 'data-watch-video')
        self.assertContains(response, 'target="_blank" rel="noopener noreferrer"')
        self.assertContains(response, 'https://www.youtube.com/results?search_query=')
        self.assertContains(response, 'Unlisted movement')

    def test_sunday_active_recovery_exercise_is_rendered_for_its_demo(self):
        self.profile.workout_days_per_week = 4
        self.profile.activity_level = 'moderately_active'
        self.profile.save()
        self.plan.workout_plan = (
            'Monday: Strength\n'
            'Tuesday: Active recovery: Gentle stretching or an easy walk'
        )
        self.plan.save()
        monday = timezone.localdate() - timedelta(days=timezone.localdate().weekday())
        sunday = monday + timedelta(days=6)

        response = self.client.get(reverse('workout'), {'day': sunday.isoformat()})

        self.assertContains(
            response,
            'data-exercise-name="Active recovery: Gentle stretching or an easy walk"',
        )
        self.assertContains(response, 'data-exercise-media-url="/static/data/exercise_media.json"')

    def test_exercise_video_rejects_youtube_search_urls(self):
        video = ExerciseVideo(
            exercise_name='Test exercise',
            video_url='https://www.youtube.com/results?search_query=squat',
        )

        with self.assertRaises(ValidationError):
            video.clean()

    def test_exercise_mapping_references_bundled_licensed_frames(self):
        project_root = Path(__file__).resolve().parent.parent
        mapping_path = project_root / 'static' / 'data' / 'exercise_media.json'
        mapping = json.loads(mapping_path.read_text(encoding='utf-8'))

        self.assertEqual(mapping['license']['name'], 'Unlicense')
        self.assertTrue(mapping['exercises'])
        for exercise in mapping['exercises'].values():
            for frame in exercise.get('frames', []):
                self.assertTrue(frame.startswith('/static/media/exercises/'))
                self.assertTrue((project_root / frame.lstrip('/')).is_file())

    def test_sunday_walk_media_alias_uses_bundled_frames(self):
        project_root = Path(__file__).resolve().parent.parent
        mapping_path = project_root / 'static' / 'data' / 'exercise_media.json'
        mapping = json.loads(mapping_path.read_text(encoding='utf-8'))
        exercise = mapping['exercises']['gentle_stretching_or_an_easy_walk']

        self.assertEqual(exercise['anim'], '/static/media/exercises/comfortable_walk.webp')
        self.assertEqual(exercise['steps'], [])
        self.assertTrue((project_root / exercise['anim'].lstrip('/')).is_file())
        self.assertTrue((project_root / exercise['gif'].lstrip('/')).is_file())

    def test_meal_media_entries_reference_local_images_and_credit_open_licenses(self):
        project_root = Path(__file__).resolve().parent.parent
        mapping_path = project_root / 'static' / 'data' / 'meal_media.json'
        mapping = json.loads(mapping_path.read_text(encoding='utf-8'))

        for meal in mapping['meals'].values():
            image = meal.get('image')
            if image:
                self.assertTrue(image.startswith('/static/'))
                self.assertTrue((project_root / image.lstrip('/')).is_file())
            attribution = meal.get('attribution')
            if attribution:
                self.assertTrue(attribution['license'].startswith('CC BY'))
                self.assertTrue(attribution['license_url'].startswith('https://creativecommons.org/'))
                self.assertTrue(attribution['source'].startswith('https://'))

    def test_meal_choices_save_one_option_for_each_main_meal(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()
        options = {
            meal_type: MealOption.objects.filter(plan=self.plan, meal_type=meal_type).first()
            for meal_type in ('breakfast', 'lunch', 'dinner', 'snack')
        }

        response = self.client.post(reverse('diet'), {
            **{meal_type: option.pk for meal_type, option in options.items()},
        })

        today = timezone.localdate()
        self.assertRedirects(response, f'{reverse("diet")}?day={today.isoformat()}')
        self.assertEqual(UserMealSelection.objects.filter(user=self.user, plan=self.plan).count(), 4)
        response = self.client.get(reverse('diet'))
        self.assertContains(response, '4 / 4 meals chosen')
        self.assertContains(response, 'Known calorie estimates only')
        self.assertEqual(
            response.context['meal_days'][today.weekday()]['calories'],
            sum(option.calories or 0 for option in options.values()),
        )

    def test_meal_choices_return_json_when_requested_and_persist(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()
        options = {
            meal_type: MealOption.objects.filter(plan=self.plan, meal_type=meal_type).first()
            for meal_type in ('breakfast', 'lunch', 'dinner', 'snack')
        }

        response = self.client.post(
            reverse('diet'),
            {meal_type: option.pk for meal_type, option in options.items()},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get('Content-Type'),
            'application/json',
            response.content[:500].decode(),
        )
        self.assertEqual(response.json(), {
            'ok': True,
            'total_calories': sum(option.calories or 0 for option in options.values()),
            'meals_chosen': 4,
            'has_unknown_calories': True,
            'target_calories': self.plan.daily_calories,
        })
        self.assertEqual(
            UserMealSelection.objects.filter(user=self.user, plan=self.plan).count(),
            4,
        )

    def test_meal_choice_can_be_cleared_and_persists_after_refresh(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()
        meal_types = ('breakfast', 'lunch', 'dinner', 'snack')
        options = {
            meal_type: MealOption.objects.filter(plan=self.plan, meal_type=meal_type).first()
            for meal_type in meal_types
        }
        self.client.post(
            reverse('diet'),
            {meal_type: option.pk for meal_type, option in options.items()},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )

        response = self.client.post(
            reverse('diet'),
            {
                'breakfast': options['breakfast'].pk,
                'lunch': options['lunch'].pk,
                'snack': options['snack'].pk,
            },
            HTTP_ACCEPT='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['meals_chosen'], 3)
        self.assertFalse(UserMealSelection.objects.filter(
            user=self.user,
            plan=self.plan,
            meal_type='dinner',
            date=timezone.localdate(),
        ).exists())
        refreshed = self.client.get(reverse('diet'))
        self.assertContains(refreshed, '3 / 4 meals chosen')
        self.assertEqual(
            refreshed.context['meal_days'][timezone.localdate().weekday()]['meals_eaten'],
            3,
        )
        fallback_response = self.client.post(
            reverse('diet'),
            {'breakfast': options['breakfast'].pk},
        )
        self.assertRedirects(
            fallback_response,
            f'{reverse("diet")}?day={timezone.localdate().isoformat()}',
        )
        self.assertEqual(
            UserMealSelection.objects.filter(user=self.user, plan=self.plan).count(),
            1,
        )

    def test_invalid_meal_json_request_returns_validation_errors_without_saving(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()
        options = {
            meal_type: MealOption.objects.filter(plan=self.plan, meal_type=meal_type).first()
            for meal_type in ('breakfast', 'lunch', 'dinner')
        }

        response = self.client.post(
            reverse('diet'),
            {
                **{meal_type: option.pk for meal_type, option in options.items()},
                'snack': 'not-a-valid-option',
            },
            HTTP_ACCEPT='application/json',
        )

        self.assertEqual(response.status_code, 400, response.content[:500].decode())
        self.assertFalse(response.json()['ok'])
        self.assertIn('snack', response.json()['errors'])
        self.assertFalse(UserMealSelection.objects.filter(user=self.user, plan=self.plan).exists())

    def test_meal_choices_are_saved_per_selected_weekday(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()
        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        second_day = week_start + timedelta(days=(today.weekday() + 1) % 7)
        meal_types = ('breakfast', 'lunch', 'dinner', 'snack')
        first_options = {
            meal_type: MealOption.objects.filter(plan=self.plan, meal_type=meal_type).first()
            for meal_type in meal_types
        }
        second_options = {
            meal_type: MealOption.objects.filter(plan=self.plan, meal_type=meal_type).last()
            for meal_type in meal_types
        }

        self.client.post(reverse('diet'), {
            **{meal_type: option.pk for meal_type, option in first_options.items()},
            'day': today.isoformat(),
        })
        response = self.client.post(
            f'{reverse("diet")}?day={second_day.isoformat()}',
            {
                **{meal_type: option.pk for meal_type, option in second_options.items()},
                'day': second_day.isoformat(),
            },
        )

        self.assertRedirects(response, f'{reverse("diet")}?day={second_day.isoformat()}')
        self.assertEqual(
            UserMealSelection.objects.filter(user=self.user, plan=self.plan, date=today).count(),
            4,
        )
        self.assertEqual(
            UserMealSelection.objects.filter(user=self.user, plan=self.plan, date=second_day).count(),
            4,
        )
        selected_day = self.client.get(reverse('diet'), {'day': second_day.isoformat()})
        self.assertEqual(selected_day.context['selected_day_key'], second_day.isoformat())
        self.assertEqual(
            selected_day.context['meal_days'][second_day.weekday()]['meals_eaten'],
            4,
        )

    def test_meal_choice_rejects_an_option_from_another_plan(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()
        other_plan = Plan.objects.create(
            title='Different plan',
            goal='weight_loss',
            bmi_category='Normal',
            diet_plan='Breakfast: Oats',
            workout_plan='Monday: Walk',
            daily_calories=1700,
        )
        other_option = MealOption.objects.create(
            plan=other_plan,
            meal_type='breakfast',
            title='Other plan option',
            description='Not valid for this plan.',
            calories=300,
        )
        response = self.client.post(reverse('diet'), {
            'breakfast': other_option.pk,
            'lunch': MealOption.objects.filter(plan=self.plan, meal_type='lunch').first().pk,
            'dinner': MealOption.objects.filter(plan=self.plan, meal_type='dinner').first().pk,
            'snack': MealOption.objects.filter(plan=self.plan, meal_type='snack').first().pk,
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(UserMealSelection.objects.filter(user=self.user).count(), 0)
        self.assertContains(response, 'Please choose valid meal options for the selected day.')

    def test_exercise_checkoffs_persist_and_complete_daily_streak(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()
        self.plan.workout_plan = (
            'Monday: Upper Body - Squats 3x10, Push-ups 3x8 + Plank 3x30s\n'
            'Tuesday: Walk 25 mins\n'
            'Wednesday: Mobility flow'
        )
        self.plan.save()
        exercises = split_workout_exercises('Upper Body - Squats 3x10, Push-ups 3x8 + Plank 3x30s')
        self.assertEqual(exercises, ['Squats 3x10', 'Push-ups 3x8', 'Plank 3x30s'])
        monday = timezone.localdate() - timedelta(days=timezone.localdate().weekday())

        for exercise in exercises:
            response = self.client.post(reverse('exercise_done'), {
                'date': monday.isoformat(),
                'day': 'Monday',
                'exercise': exercise,
                'completed': '1',
            })
            self.assertRedirects(response, f'{reverse("workout")}?day={monday.isoformat()}#day-monday')

        self.assertEqual(WorkoutExerciseLog.objects.filter(user=self.user).count(), 3)
        self.assertTrue(WorkoutLog.objects.filter(user=self.user, date=monday).exists())
        response = self.client.get(reverse('progress'))
        self.assertEqual(response.context['total_exercises_completed'], 3)
        self.assertContains(response, 'Workout checklist progress')
        self.assertContains(response, 'Weekly workout completion')

        self.client.post(reverse('exercise_done'), {
            'date': monday.isoformat(),
            'day': 'Monday',
            'exercise': exercises[0],
            'completed': '0',
        })
        self.assertFalse(WorkoutLog.objects.filter(user=self.user, date=monday).exists())

    def test_exercise_checkoff_ajax_returns_server_progress_counts(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()
        monday = timezone.localdate() - timedelta(days=timezone.localdate().weekday())
        payload = {
            'date': monday.isoformat(),
            'day': 'Monday',
            'exercise': 'Full-body strength',
            'completed': '1',
        }

        response = self.client.post(
            reverse('exercise_done'),
            payload,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['ok'], True)
        self.assertEqual(response.json()['completed'], True)
        self.assertEqual(response.json()['day_done'], 1)
        self.assertEqual(response.json()['day_total'], 1)
        self.assertEqual(response.json()['week_done'], 1)
        self.assertGreaterEqual(response.json()['week_total'], response.json()['week_done'])

        payload['completed'] = '0'
        response = self.client.post(
            reverse('exercise_done'),
            payload,
            HTTP_ACCEPT='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['ok'], True)
        self.assertEqual(response.json()['completed'], False)
        self.assertEqual(response.json()['day_done'], 0)
        self.assertEqual(response.json()['day_total'], 1)

    def test_exercise_checkoff_rejects_exercises_not_in_the_current_plan(self):
        self.profile.workout_days_per_week = 3
        self.profile.activity_level = 'moderately_active'
        self.profile.save()
        response = self.client.post(reverse('exercise_done'), {
            'date': timezone.localdate().isoformat(),
            'day': 'Monday',
            'exercise': 'Unlisted exercise',
            'completed': '1',
        }, follow=True)

        self.assertEqual(WorkoutExerciseLog.objects.filter(user=self.user).count(), 0)
        self.assertContains(response, 'That exercise is not part of your scheduled workout.')

    def test_seven_day_schedule_includes_active_recovery_instead_of_rest(self):
        for days_per_week in (3, 4, 5, 7):
            with self.subTest(days_per_week=days_per_week):
                days = recommend_workout_schedule(self.plan.workout_plan, days_per_week)

                self.assertEqual(len(days), 7)
                self.assertEqual(
                    sum(day['details'] != 'Rest and recovery' for day in days),
                    days_per_week,
                )
                if days_per_week == 7:
                    self.assertIn('Active recovery', days[-1]['details'])

    def test_workout_circuit_parenthetical_becomes_individual_exercises(self):
        exercises = split_workout_exercises(
            'Full-body light circuit 3x12 (squats, rows, bicep curls, overhead triceps)'
        )

        self.assertEqual(exercises, ['squats', 'rows', 'bicep curls', 'overhead triceps'])


class MealEstimateCalibrationTests(TestCase):
    def setUp(self):
        self.plan = Plan.objects.create(
            title='Calibration test plan',
            goal='maintenance',
            bmi_category='Normal',
            diet_plan='Breakfast: Eggs',
            workout_plan='Monday: Walk',
            daily_calories=2000,
        )
        self.options = []
        meal_data = {
            'breakfast': [('Breakfast one', 300), ('Breakfast two', 320), ('Breakfast three', 340)],
            'lunch': [('Lunch one', 400), ('Lunch two', 420), ('Lunch three', 440)],
            'dinner': [('Dinner one', 400), ('Dinner two', 420), ('Dinner three', 440)],
            'snack': [
                ('Fresh fruit and plain yogurt', None),
                ('Roasted chickpeas and cucumber', None),
                ('Seasonal fruit with nuts', None),
            ],
        }
        for meal_type, entries in meal_data.items():
            for position, (title, calories) in enumerate(entries, start=1):
                self.options.append(MealOption.objects.create(
                    plan=self.plan,
                    meal_type=meal_type,
                    title=title,
                    description='Current meal description.',
                    calories=calories,
                    position=position,
                ))
        self.user = User.objects.create_user(username='meal-calibration-member')
        UserMealSelection.objects.create(
            user=self.user,
            plan=self.plan,
            meal_type='breakfast',
            option=self.options[0],
        )

    def test_command_dry_run_and_apply_preserve_rows_and_selections(self):
        before_ids = set(MealOption.objects.values_list('pk', flat=True))
        selection = UserMealSelection.objects.get(user=self.user)
        output = StringIO()

        call_command('calibrate_meal_estimates', stdout=output)
        self.assertIn('dry run', output.getvalue())
        self.assertEqual(
            MealOption.objects.filter(meal_type='snack', calories__isnull=True).count(),
            3,
        )

        call_command('calibrate_meal_estimates', '--apply', stdout=StringIO())

        self.assertEqual(set(MealOption.objects.values_list('pk', flat=True)), before_ids)
        self.assertEqual(UserMealSelection.objects.get(pk=selection.pk).option_id, self.options[0].pk)
        options_by_type = {
            meal_type: list(MealOption.objects.filter(plan=self.plan, meal_type=meal_type))
            for meal_type in ('breakfast', 'lunch', 'dinner', 'snack')
        }
        self.assertTrue(all(option.calories is not None for option in MealOption.objects.filter(plan=self.plan)))
        high_total = sum(max(option.calories for option in options) for options in options_by_type.values())
        low_total = sum(min(option.calories for option in options) for options in options_by_type.values())
        self.assertGreaterEqual(high_total, self.plan.daily_calories * 0.95)
        self.assertGreaterEqual(low_total, self.plan.daily_calories * 0.75)
        self.assertIn('1 cup plain yogurt', options_by_type['snack'][0].description)
