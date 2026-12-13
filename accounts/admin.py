"""
Admin panel setup for the accounts app.

Members are Django Users. We show each user's Profile on the same edit page
("inline"), so the admin can add, edit and delete members in one place.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .models import Profile


class ProfileInline(admin.StackedInline):
    """Show the profile fields underneath the user fields."""
    model = Profile
    can_delete = False


class MemberAdmin(UserAdmin):
    """Django's normal user admin, plus the profile and some extra columns."""
    inlines = [ProfileInline]
    list_display = ['username', 'email', 'date_joined', 'is_staff', 'is_active']
    list_filter = ['is_staff', 'is_active', 'date_joined']
    search_fields = ['username', 'email', 'first_name', 'last_name']


# Replace Django's default User admin with ours
admin.site.unregister(User)
admin.site.register(User, MemberAdmin)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'age', 'gender', 'fitness_goal', 'target_weight', 'created_at']
    list_filter = ['gender', 'fitness_goal']
    search_fields = ['user__username', 'phone']
