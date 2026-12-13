"""
URLs for the tracker app.

Format: path('address/', function_to_run, name='nickname')
<int:record_id> captures a number from the address and passes it to the view.
"""
from django.urls import path

from . import admin_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('admin-panel/', admin_views.dashboard, name='admin_dashboard'),
    path('admin-panel/users/', admin_views.user_list, name='admin_users'),
    path('admin-panel/users/<int:user_id>/', admin_views.user_detail, name='admin_user_detail'),
    path('admin-panel/users/<int:user_id>/status/', admin_views.toggle_user_status, name='admin_user_status'),
    path('admin-panel/users/<int:user_id>/delete/', admin_views.delete_user, name='admin_user_delete'),
    path('admin-panel/diet-plans/', admin_views.diet_plan_list, name='admin_diet_plans'),
    path('admin-panel/workout-plans/', admin_views.workout_plan_list, name='admin_workout_plans'),
    path('admin-panel/plans/add/', admin_views.plan_form, name='admin_plan_add'),
    path('admin-panel/plans/<int:plan_id>/edit/', admin_views.plan_form, name='admin_plan_edit'),
    path('admin-panel/plans/<int:plan_id>/delete/', admin_views.delete_plan, name='admin_plan_delete'),
    path('admin-panel/bmi-analytics/', admin_views.bmi_analytics, name='admin_bmi_analytics'),
    path('admin-panel/feedback/', admin_views.feedback_list, name='admin_feedback'),
    path('admin-panel/feedback/<int:feedback_id>/', admin_views.feedback_detail, name='admin_feedback_detail'),
    path('admin-panel/feedback/<int:feedback_id>/review/', admin_views.toggle_feedback_reviewed, name='admin_feedback_review'),
    path('admin-panel/feedback/<int:feedback_id>/delete/', admin_views.delete_feedback, name='admin_feedback_delete'),
    path('admin-panel/reports/', admin_views.reports, name='admin_reports'),
    path('admin-panel/profile/', admin_views.admin_profile, name='admin_profile'),
    path('admin-panel/password/', admin_views.admin_password_change, name='admin_password_change'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('bmi/', views.bmi_calculator, name='bmi'),
    path('bmi/result/<int:record_id>/', views.bmi_result, name='bmi_result'),
    path('goal/', views.goal_select, name='goal'),
    path('plan/', views.my_plan, {'section': 'diet'}, name='plan'),
    path('plan/done/', views.mark_workout_done, name='workout_done'),
    path('plan/exercise/', views.toggle_exercise_done, name='exercise_done'),
    path('diet/', views.my_plan, {'section': 'diet'}, name='diet'),
    path('workout/', views.my_plan, {'section': 'workout'}, name='workout'),
    path('recovery/', views.recovery, name='recovery'),
    path('motivation/', views.motivation, name='motivation'),
    path('settings/', views.profile_settings, name='settings'),
    path('progress/', views.progress, name='progress'),
    path('progress/delete/<int:record_id>/', views.delete_record, name='delete_record'),
    path('feedback/', views.feedback, name='feedback'),
]
