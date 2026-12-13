"""
Views for the accounts app.

A view is a normal Python function: it receives the request and returns a page.
Login and logout use Django's ready-made views (see accounts/urls.py).
"""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render

from .forms import ProfileForm, RegisterForm, UserForm
from .models import Profile, get_profile


def register_view(request):
    """Show the sign-up form, and create the account when it is submitted."""

    # Someone already logged in does not need to register
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        # The user pressed "Create account": fill the form with what they typed
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()   # saves username, email and the hashed password

            # Create the profile with the extra details from the form
            Profile.objects.create(
                user=user,
                age=form.cleaned_data['age'],
                gender=form.cleaned_data['gender'],
            )

            login(request, user)   # log them in straight away
            messages.success(request, f'Welcome to FitTrack, {user.username}! Start by checking your BMI.')
            return redirect('bmi')
    else:
        # First visit: show an empty form
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


@login_required   # only logged-in users can open this page
def profile_view(request):
    """Manage account, fitness details, and password in one place."""
    if request.user.is_staff:
        return redirect('admin_profile')

    profile = get_profile(request.user)

    if request.method == 'POST' and request.POST.get('form_type') == 'password':
        password_form = PasswordChangeForm(request.user, request.POST)
        user_form = UserForm(instance=request.user)
        profile_form = ProfileForm(instance=profile)
        if password_form.is_valid():
            user = password_form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password has been updated.')
            return redirect('profile')
    elif request.method == 'POST':
        # instance=... means "edit this existing row" instead of creating a new one
        user_form = UserForm(request.POST, instance=request.user)
        profile_form = ProfileForm(request.POST, instance=profile)
        password_form = PasswordChangeForm(request.user)

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('profile')
    else:
        user_form = UserForm(instance=request.user)
        profile_form = ProfileForm(instance=profile)
        password_form = PasswordChangeForm(request.user)

    return render(request, 'accounts/profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'password_form': password_form,
        'profile': profile,
    })
