"""
Forms for the accounts app.

A form describes the fields of an HTML form and checks (validates) what the user typed.
"""
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Profile


class RegisterForm(UserCreationForm):
    """
    Sign-up form.

    UserCreationForm (built into Django) already gives us: username, password,
    confirm password, and all the password checks. We add email, age and gender.
    """
    email = forms.EmailField(required=False)
    age = forms.IntegerField(min_value=0, max_value=100)
    # The empty first option makes the user choose instead of defaulting to 'Male'
    gender = forms.ChoiceField(choices=[('', 'Choose...')] + Profile.GENDER_CHOICES)

    class Meta:
        model = User
        fields = ['username', 'email']

    def clean_email(self):
        """Stop two accounts from using the same email address."""
        email = self.cleaned_data['email']
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class UserForm(forms.ModelForm):
    """Edit the details stored in Django's User table."""

    class Meta:
        model = User
        fields = ['email']


class ProfileForm(forms.ModelForm):
    """Edit the details stored in our Profile table."""

    class Meta:
        model = Profile
        fields = ['age', 'gender', 'phone', 'target_weight']
        labels = {'target_weight': 'Target weight (kg)'}

    def clean_target_weight(self):
        """Target weight is optional, but if given it must be realistic."""
        target = self.cleaned_data.get('target_weight')
        if target is not None and (target < 20 or target > 300):
            raise forms.ValidationError('Target weight must be between 20 and 300 kg.')
        return target
