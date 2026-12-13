"""
Admin panel setup for the tracker app.

@admin.register(...) adds a table to the admin panel at /admin/.
The settings inside each class control the list page:
  list_display  = columns in the table
  list_filter   = filters in the right sidebar
  search_fields = what the search box looks through
"""
from django.contrib import admin

from .models import (
    BMIRecord,
    ExerciseVideo,
    Feedback,
    MealOption,
    Plan,
    WorkoutExerciseLog,
    WorkoutLog,
)


class MealOptionInline(admin.TabularInline):
    model = MealOption
    extra = 0


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ['title', 'goal', 'bmi_category', 'workout_difficulty', 'daily_calories', 'updated_at']
    list_filter = ['goal', 'bmi_category', 'workout_difficulty']
    search_fields = ['title', 'diet_plan', 'workout_plan']
    inlines = [MealOptionInline]


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ['subject', 'user', 'rating', 'created_at', 'is_reviewed']
    list_filter = ['is_reviewed', 'rating']
    search_fields = ['subject', 'message', 'user__username']
    list_editable = ['is_reviewed']   # tick "reviewed" straight from the list
    actions = ['mark_reviewed']

    @admin.action(description='Mark selected feedback as reviewed')
    def mark_reviewed(self, request, queryset):
        queryset.update(is_reviewed=True)


@admin.register(BMIRecord)
class BMIRecordAdmin(admin.ModelAdmin):
    list_display = ['user', 'bmi', 'category', 'weight_kg', 'height_cm', 'date']
    list_filter = ['category']
    search_fields = ['user__username']


@admin.register(WorkoutLog)
class WorkoutLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'date']
    search_fields = ['user__username']


@admin.register(WorkoutExerciseLog)
class WorkoutExerciseLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'day_label', 'exercise', 'completed_at']
    list_filter = ['day_label', 'date']
    search_fields = ['user__username', 'exercise']


@admin.register(ExerciseVideo)
class ExerciseVideoAdmin(admin.ModelAdmin):
    list_display = ['exercise_name', 'video_url']
    search_fields = ['exercise_name']
