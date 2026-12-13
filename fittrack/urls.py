"""
Main URL list for the whole project.

Each path() connects a web address to the code that handles it.
include() hands a group of addresses over to an app's own urls.py.
"""
from django.contrib import admin
from django.urls import path, include

# Titles shown at the top of the built-in admin panel
admin.site.site_header = 'FitTrack Admin'
admin.site.site_title = 'FitTrack Admin'
admin.site.index_title = 'Manage members, plans and feedback'

urlpatterns = [
    path('admin/', admin.site.urls),               # built-in admin panel
    path('accounts/', include('accounts.urls')),   # register, login, logout, profile
    path('', include('tracker.urls')),             # home, dashboard, bmi, plan, progress...
]
