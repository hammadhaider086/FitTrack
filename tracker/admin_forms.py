"""Forms for the staff-only FitTrack management panel."""
from django import forms

from accounts.forms import UserForm
from .models import Plan


class PlanManagementForm(forms.ModelForm):
    class Meta:
        model = Plan
        fields = [
            'title',
            'goal',
            'bmi_category',
            'diet_plan',
            'workout_plan',
            'workout_difficulty',
            'daily_calories',
        ]
        widgets = {
            'diet_plan': forms.Textarea(attrs={'rows': 7}),
            'workout_plan': forms.Textarea(attrs={'rows': 7}),
            'daily_calories': forms.NumberInput(attrs={'min': 1}),
        }


class AdminProfileForm(UserForm):
    """Admins may edit their account name and email without fitness fields."""
