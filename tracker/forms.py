"""
Forms for the tracker app. Each form lists its fields and checks the input.
"""
from django import forms

from accounts.models import Profile
from .models import Feedback
from .utils import MAX_HEIGHT, MAX_WEIGHT, MIN_HEIGHT, MIN_WEIGHT


class BMIForm(forms.Form):
    """Accept metric or imperial measurements and normalize them for BMI records."""
    height_unit = forms.ChoiceField(
        choices=[('cm', 'cm'), ('imperial', 'ft & in')],
        initial='cm',
        widget=forms.Select(attrs={'aria-label': 'Height unit', 'class': 'bmi-unit-select'}),
    )
    height_cm = forms.FloatField(
        label='Height (cm)',
        required=False,
        min_value=MIN_HEIGHT,
        max_value=MAX_HEIGHT,
        widget=forms.NumberInput(attrs={'placeholder': 'e.g. 167', 'step': '0.1'}),
    )
    height_feet = forms.IntegerField(
        required=False,
        min_value=1,
        max_value=8,
        widget=forms.NumberInput(attrs={'placeholder': '5', 'step': '1', 'inputmode': 'numeric'}),
    )
    height_inches = forms.FloatField(
        required=False,
        min_value=0,
        max_value=11.9,
        widget=forms.NumberInput(attrs={'placeholder': '6', 'step': '0.1', 'inputmode': 'decimal'}),
    )
    weight_unit = forms.ChoiceField(
        choices=[('kg', 'kg'), ('lb', 'lb')],
        initial='kg',
        widget=forms.Select(attrs={'aria-label': 'Weight unit', 'class': 'bmi-unit-select'}),
    )
    weight_value = forms.FloatField(
        required=False,
        widget=forms.NumberInput(attrs={
            'placeholder': 'e.g. 60',
            'step': '0.1',
            'min': MIN_WEIGHT,
            'max': MAX_WEIGHT,
        }),
    )

    def clean(self):
        cleaned_data = super().clean()

        height_unit = cleaned_data.get('height_unit')
        if height_unit == 'cm':
            height_cm = cleaned_data.get('height_cm')
            if height_cm is None:
                if not self.has_error('height_cm'):
                    self.add_error('height_cm', 'Enter your height.')
            elif not MIN_HEIGHT <= height_cm <= MAX_HEIGHT:
                self.add_error('height_cm', f'Height must be between {MIN_HEIGHT} and {MAX_HEIGHT} cm.')
        elif height_unit == 'imperial':
            feet = cleaned_data.get('height_feet')
            inches = cleaned_data.get('height_inches')
            if feet is None:
                if not self.has_error('height_feet'):
                    self.add_error('height_feet', 'Enter the number of feet.')
            if inches is None:
                if not self.has_error('height_inches'):
                    self.add_error('height_inches', 'Enter the number of inches.')
            if feet is not None and inches is not None:
                height_cm = (feet * 12 + inches) * 2.54
                if not MIN_HEIGHT <= height_cm <= MAX_HEIGHT:
                    self.add_error(
                        'height_feet',
                        f'Height must be between {MIN_HEIGHT} and {MAX_HEIGHT} cm.',
                    )
                else:
                    cleaned_data['height_cm'] = height_cm

        weight_value = cleaned_data.get('weight_value')
        weight_unit = cleaned_data.get('weight_unit')
        if weight_value is None:
            if not self.has_error('weight_value'):
                self.add_error('weight_value', 'Enter your weight.')
        elif weight_unit in ('kg', 'lb'):
            weight_kg = weight_value if weight_unit == 'kg' else weight_value * 0.45359237
            if not MIN_WEIGHT <= weight_kg <= MAX_WEIGHT:
                self.add_error(
                    'weight_value',
                    f'Weight must be between {MIN_WEIGHT} and {MAX_WEIGHT} kg.',
                )
            else:
                cleaned_data['weight_kg'] = weight_kg

        return cleaned_data


class GoalForm(forms.Form):
    """Fitness goal and workout preferences used to tailor the user's plan."""
    fitness_goal = forms.ChoiceField(choices=Profile.GOAL_CHOICES)
    workout_days_per_week = forms.ChoiceField(
        choices=[
            (str(days), f'{label} a week')
            for days, label in Profile.WORKOUT_DAYS_CHOICES
        ],
        label='How many days a week would you like to work out?',
        initial='3',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
    activity_level = forms.ChoiceField(
        choices=Profile.ACTIVITY_LEVEL_CHOICES,
        label='How active are you on a typical day?',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
    workout_difficulty = forms.ChoiceField(
        choices=Profile.WORKOUT_DIFFICULTY_CHOICES,
        label='What workout level feels right for you?',
        help_text='Choose Beginner, Intermediate, or Advanced based on your current experience.',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )


class MealSelectionForm(forms.Form):
    """Choose optional meal options for the selected date."""

    def __init__(self, *args, plan, initial_selections=None, **kwargs):
        super().__init__(*args, **kwargs)
        initial_selections = initial_selections or {}
        for meal_type, label in (
            ('breakfast', 'Breakfast'),
            ('lunch', 'Lunch'),
            ('dinner', 'Dinner'),
            ('snack', 'Snack'),
        ):
            self.fields[meal_type] = forms.ModelChoiceField(
                label=label,
                queryset=plan.meal_options.filter(meal_type=meal_type),
                empty_label=None,
                required=False,
                widget=forms.RadioSelect,
            )
            selected = initial_selections.get(meal_type)
            if selected:
                self.initial[meal_type] = selected.pk


class FeedbackForm(forms.ModelForm):
    """Built from the Feedback table, so the fields and checks come from models.py."""

    class Meta:
        model = Feedback
        fields = ['message', 'rating']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 5, 'placeholder': 'What do you like? What should we improve?'}),
        }
