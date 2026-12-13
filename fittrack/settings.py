"""
Settings for the FitTrack project.

This file is a list of normal Python variables. Django reads them when it starts.
"""

from pathlib import Path

# BASE_DIR = the FitTrack folder. Other paths are built from it, e.g. BASE_DIR / 'templates'
BASE_DIR = Path(__file__).resolve().parent.parent


# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-fittrack-university-project-change-me-before-deploying'

# DEBUG = True shows detailed error pages while we develop
DEBUG = True

ALLOWED_HOSTS = []


# Apps that make up the project
INSTALLED_APPS = [
    'django.contrib.admin',          # built-in admin panel at /admin/
    'django.contrib.auth',           # users, passwords, login
    'django.contrib.contenttypes',
    'django.contrib.sessions',       # remembers who is logged in
    'django.contrib.messages',       # green/red messages like "BMI saved"
    'django.contrib.staticfiles',    # CSS, JavaScript and images
    'accounts',                      # our app: users and profiles
    'tracker',                       # our app: BMI, plans, workouts, feedback
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',          # protects every form with a CSRF token
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'fittrack.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],   # our HTML pages live in the templates folder
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'fittrack.wsgi.application'


# Database: SQLite keeps everything in one file called db.sqlite3
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# To use MySQL instead: pip install mysqlclient, then replace DATABASES above with:
# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.mysql',
#         'NAME': 'fittrack_db',
#         'USER': 'root',
#         'PASSWORD': 'yourpassword',
#         'HOST': 'localhost',
#         'PORT': '3306',
#     }
# }


# Keep signup straightforward while requiring a basic minimum password length.
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 6},
    },
]


# Language and time
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Karachi'      # show dates in Pakistan time
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, images)
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Page names used by the login system
LOGIN_URL = 'login'                 # logged-out users get sent here
LOGIN_REDIRECT_URL = 'dashboard'    # where you land after logging in
LOGOUT_REDIRECT_URL = 'home'        # where you land after logging out
