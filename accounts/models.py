"""
Database tables for the accounts app.

Django already has a User table (username, email, password).
We add a Profile table for the extra fitness details, linked one-to-one to User.
"""
from django.contrib.auth.models import User
from django.db import models


class Profile(models.Model):
    """Extra details for one user, including fitness goals and training preferences."""

    # Choices are lists of (value saved in database, label shown to the user)
    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]

    GOAL_CHOICES = [
        ('weight_loss', 'Weight Loss'),
        ('muscle_gain', 'Muscle Gain'),
        ('maintenance', 'Maintenance'),
    ]

    ACTIVITY_LEVEL_CHOICES = [
        ('sedentary', 'Sedentary'),
        ('lightly_active', 'Lightly active'),
        ('moderately_active', 'Moderately active'),
        ('very_active', 'Very active'),
    ]
    WORKOUT_DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]
    WORKOUT_DAYS_CHOICES = [
        (3, '3 days'),
        (4, '4 days'),
        (5, '5 days'),
        (7, '7 days'),
    ]

    # OneToOneField: each user has exactly one profile.
    # on_delete=CASCADE: if the user is deleted, delete their profile too.
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    age = models.PositiveIntegerField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    fitness_goal = models.CharField(max_length=20, choices=GOAL_CHOICES, blank=True)
    workout_days_per_week = models.PositiveSmallIntegerField(
        choices=WORKOUT_DAYS_CHOICES,
        null=True,
        blank=True,
    )
    activity_level = models.CharField(
        max_length=20,
        choices=ACTIVITY_LEVEL_CHOICES,
        blank=True,
    )
    workout_difficulty = models.CharField(
        max_length=20,
        choices=WORKOUT_DIFFICULTY_CHOICES,
        blank=True,
    )
    target_weight = models.FloatField(null=True, blank=True)   # in kg, set by the user
    created_at = models.DateTimeField(auto_now_add=True)       # filled in automatically

    def __str__(self):
        # How a profile appears in the admin panel
        return f'Profile of {self.user.username}'


def get_profile(user):
    """
    Return the profile of this user.

    Users made with "createsuperuser" do not get a profile automatically,
    so if none exists yet we create an empty one here.
    """
    profile = Profile.objects.filter(user=user).first()
    if profile is None:
        profile = Profile.objects.create(user=user)
    return profile
