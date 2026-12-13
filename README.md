# FitTrack – Personalized Workout & Diet Planner

A Django web app that calculates your BMI, matches you to one of 12 diet and
workout plans (with Pakistani / South Asian meals), and tracks your progress.

University project for **Web Programming with Python**.
Built with Python, Django, HTML, CSS, JavaScript and SQLite.

---

## Features

**For users**
- Register, log in and log out (passwords are hashed by Django)
- Email is optional; passwords must be at least 6 characters
- BMI calculator with a coloured category badge and an explanation
- Healthy weight range for your height, and an optional target weight
- Choose a goal: Weight Loss, Muscle Gain or Maintenance
- Choose Beginner, Intermediate or Advanced workout guidance with your goal
- Personalized plan: meals for the day and a Monday to Sunday workout,
  with "Watch how" links to exercise videos and a printable version
- Daily workout check-off with a streak counter
- Progress page with a history table and a weight/BMI chart (Chart.js)
- Feedback form with a 1–5 star rating
- Profile page to edit personal details
- Responsive light and dark palettes, defaulting to your system preference
- Recovery and motivation spaces for rest, consistency and encouragement

**For staff administrators** (FitTrack management panel at `/admin-panel/`)
- Platform dashboard with live user, plan and feedback totals
- Searchable user management with account activation and deletion controls
- Diet and workout plan management, including workout difficulty
- Aggregated BMI category analytics and platform reports
- Feedback review, administrator profile settings and secure password changes
- The existing Django data administration remains available at `/admin/` to authorized staff

---

## Setup (Windows)

Open a terminal in the `FitTrack` folder and run these one at a time:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_plans
python manage.py calibrate_meal_estimates --apply
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

On Mac/Linux, use `source venv/bin/activate` instead of `venv\Scripts\activate`.

Then open **http://127.0.0.1:8000** in your browser.

| Command | What it does |
|---|---|
| `migrate` | Creates the database file `db.sqlite3` and all its tables |
| `seed_plans` | Adds the 12 diet and workout plans and refreshes curated meal options (safe to rerun) |
| `calibrate_meal_estimates --apply` | Adds estimated snack calories and adjusts existing meal options to each plan target; creates no rows or schema changes |
| `seed_demo` | Adds a demo user with 8 weeks of history, for presentations |
| `createsuperuser` | Creates your admin account (you choose the username and password) |
| `runserver` | Starts the website. Press `Ctrl+C` to stop it |

---

## How to log in

**As a normal user**
- Click **Create account** and sign up, or
- Use the demo account: username `demo`, password `FitTrack@2026`

**As the admin**
- Log in with the account you made with `createsuperuser`.
  An **Admin** link appears in the menu, or go to http://127.0.0.1:8000/admin/

---

## Project structure

```
FitTrack/
├── manage.py
├── requirements.txt
├── fittrack/            project settings and main URL list
├── accounts/            app 1: users and profiles (register, login, profile)
├── tracker/             app 2: BMI, plans, workouts, progress, feedback
│   ├── utils.py         BMI maths, plan matching, exercise parsing, streak
│   ├── admin_views.py   staff-only platform dashboard and management
│   ├── admin_forms.py   staff plan and profile forms
│   └── management/commands/   seed_plans.py and seed_demo.py
├── templates/           user pages and admin_panel/ management pages
└── static/              style.css and main.js
```

## Exercise media

Exercise demos are generated from the public-domain [free-exercise-db](https://github.com/yuhonas/free-exercise-db) catalogue. Clone the repository outside this project, verify that its `LICENSE.md` identifies the Unlicense, then run:

```powershell
git clone --depth 1 https://github.com/yuhonas/free-exercise-db "$env:TEMP\free-exercise-db"
python tools/build_exercise_media.py "$env:TEMP\free-exercise-db"
```

Automatic matches are accepted only at a similarity score of 0.75 or higher and when the exercise terms are a safe match; explicit manual overrides are marked in the report. Other matches remain labelled placeholders for review. The generator builds animated WebP and GIF demos, a JPG poster, and two individual JPG frames under `static/media/exercises/`; the page uses the frames for a crossfade when the browser renders an animation as a still.

For a personal clip, save it as `static/media/exercises/<exercise-slug>.mp4`; it takes precedence and plays muted, looping, inline, and only when visible. If there is no matching catalogue poster, the generator creates a clean labelled placeholder poster for the clip.

`static/data/exercise_videos.json` contains the current slug-keyed snapshot of curated `ExerciseVideo` links. Edit or add a slug and URL there to override a link; Workout falls back to a YouTube proper-form search when a slug is missing. Database edits made after this snapshot was generated are not reflected until it is refreshed.

Compress personal clips with:

```bash
ffmpeg -i in.mp4 -an -vf "scale=640:-2,fps=24" -c:v libx264 -crf 28 -movflags +faststart out.mp4
```

## Meal photos

Only exact-title matches in `static/data/meal_media.json` are shown; unmatched meals use a neutral utensils tile. The current photos are licensed under the [Pexels License](https://www.pexels.com/license/) and keep their source page in the mapping. The review script does not add a candidate photo until a person approves it.

Generate or refresh the local checklist without an API key:

```powershell
python tools/fetch_meal_photos.py
```

To search Pexels, set `PEXELS_API_KEY` in the shell and run:

```powershell
$env:PEXELS_API_KEY = "<your Pexels API key>"
python tools/fetch_meal_photos.py --search
```

Review `static/data/meal_photo_review.csv`, confirm each candidate depicts the named dish, and set `approved` to `yes` for at most one candidate per meal. Apply only those approved entries:

```powershell
python tools/fetch_meal_photos.py --apply
```

The script records the Pexels photo page, photographer, and license in the local mapping. If there is no suitable approved candidate, leave the placeholder in place.

## Database tables

| Table | App | Stores |
|---|---|---|
| User | Django | Username, email, hashed password |
| Profile | accounts | Age, gender, phone, fitness goal, target weight (one per user) |
| BMIRecord | tracker | Each BMI check: height, weight, BMI, category, date |
| Plan | tracker | 12 plans: diet, workout, daily calories |
| MealOption | tracker | Goal-based breakfast, lunch, dinner, and snack choices with estimated calories |
| UserMealSelection | tracker | The selected meal option for each user and plan |
| WorkoutLog | tracker | Each day a workout was marked done |
| WorkoutExerciseLog | tracker | Completed exercises by user, workout day, and date |
| Feedback | tracker | Subject, message, rating, reviewed or not |

## How a page works

Every page follows the same path:

**URL → `urls.py` → view function in `views.py` → calculations in `utils.py`
→ data from `models.py` → HTML in `templates/` → styled by `static/css/style.css`**

## Switching to MySQL

See the comment under `DATABASES` in `fittrack/settings.py`.
