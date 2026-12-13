"""
Command: python manage.py seed_plans

Fills the Plan table with 12 plans and keeps the curated meal options up to date.
Safe to run more than once: existing plans are preserved.
"""
from django.core.management.base import BaseCommand

from tracker.models import ExerciseVideo, MealOption, Plan, normalize_exercise_video_name

# Each plan is a dictionary. Diet: one meal per line. Workout: one day per line.
MEAL_OPTIONS = {
    'weight_loss': {
        'breakfast': [
            ('Protein oats', 'Oats cooked in low-fat milk with chia seeds and berries.', 330),
            ('Egg and chapati plate', 'Two eggs with one whole-wheat chapati and sliced tomato.', 350),
            ('Yogurt fruit bowl', 'Low-fat yogurt, one banana, a small handful of oats and almonds.', 320),
        ],
        'lunch': [
            ('Chicken and brown rice', 'Grilled chicken breast, brown rice and cucumber salad.', 470),
            ('Daal and chapati', 'Masoor daal, one whole-wheat chapati and mixed salad.', 450),
            ('Chickpea chicken bowl', 'Chana, grilled chicken, tomato, cucumber and yogurt dressing.', 480),
        ],
        'dinner': [
            ('Grilled fish plate', 'Grilled fish, roasted vegetables and a small potato.', 430),
            ('Chicken and roti', 'Low-oil chicken curry, one small whole-wheat roti and raita.', 440),
            ('Lentil vegetable bowl', 'Masoor daal with seasonal vegetables and a small serving of rice.', 410),
        ],
    },
    'muscle_gain': {
        'breakfast': [
            ('Egg and paratha plate', 'Three eggs, one lightly oiled paratha and a glass of milk.', 570),
            ('Power oats bowl', 'Oats with milk, banana, peanut butter and Greek-style yogurt.', 560),
            ('Chicken breakfast wrap', 'Whole-wheat wrap with chicken, egg and vegetables.', 540),
        ],
        'lunch': [
            ('Chicken rice bowl', 'Grilled chicken, a generous serving of rice, daal and salad.', 700),
            ('Beef and chapati plate', 'Lean beef, two whole-wheat chapatis, yogurt and vegetables.', 680),
            ('Chickpea chicken bowl', 'Chicken, chickpeas, rice, yogurt and mixed vegetables.', 710),
        ],
        'dinner': [
            ('Chicken karahi plate', 'Chicken karahi, two whole-wheat rotis and cucumber raita.', 650),
            ('Salmon and potatoes', 'Baked salmon, potatoes and a serving of green vegetables.', 620),
            ('Beef rice bowl', 'Lean beef, rice, beans and mixed vegetables.', 660),
        ],
    },
    'maintenance': {
        'breakfast': [
            ('Egg and chapati plate', 'Two eggs, one whole-wheat chapati and a cup of milk tea.', 420),
            ('Balanced oats bowl', 'Oats with milk, apple, yogurt and a few almonds.', 430),
            ('Chicken breakfast wrap', 'Whole-wheat wrap with chicken, egg and vegetables.', 440),
        ],
        'lunch': [
            ('Chicken and rice', 'Grilled chicken, brown rice, daal and fresh salad.', 580),
            ('Daal and chicken plate', 'Masoor daal, chicken tikka, one chapati and raita.', 560),
            ('Chickpea grain bowl', 'Chickpeas, brown rice, vegetables and yogurt dressing.', 570),
        ],
        'dinner': [
            ('Fish and vegetables', 'Grilled fish, seasonal vegetables and a small serving of rice.', 500),
            ('Chicken and roti', 'Low-oil chicken curry, one whole-wheat roti and raita.', 520),
            ('Bean and vegetable bowl', 'Mixed beans, vegetables, a small potato and yogurt.', 490),
        ],
    },
}

SNACK_OPTIONS = [
    ('Fresh fruit and plain yogurt', 'A flexible snack; serving size and nutrition details are not specified.', None),
    ('Roasted chickpeas and cucumber', 'A simple savory snack; serving size and nutrition details are not specified.', None),
    ('Seasonal fruit with nuts', 'A flexible snack; serving size and nutrition details are not specified.', None),
]


PLANS = [
    {
        'goal': 'weight_loss',
        'bmi_category': 'Underweight',
        'title': 'Gentle Recomposition & Core Toning (Underweight)',
        'daily_calories': 1950,
        'diet_plan': (
            'Breakfast: 2 boiled eggs with 1 whole-wheat chapati, 1 tsp olive oil, and 1 cup green tea\n'
            'Lunch: 1 cup moong daal, 1 chapati, 100g grilled chicken breast, and fresh kachumber salad\n'
            'Dinner: 150g low-oil chicken karahi with ginger, 1 small multigrain roti, and cucumber raita\n'
            'Snacks: 1 bowl fresh fruit chaat (apple, guava, pomegranate with chaat masala) and a handful of almonds'
        ),
        'workout_plan': (
            'Monday: Brisk walk 20 mins + Bodyweight squats 3x12, Incline push-ups 3x10, Plank 3x30s\n'
            'Tuesday: Light dumbbell shoulder press 3x12, Dumbbell rows 3x12, Bicycle crunches 3x15\n'
            'Wednesday: Active recovery - 25 mins cycling or brisk walk + hamstring & hip mobility\n'
            'Thursday: Glute bridges 3x15, Lunges 3x10/leg, Seated band rows 3x12, Dead bug 3x12\n'
            'Friday: Core circuit - Mountain climbers 3x20s, Bird-dog 3x12, Side plank 3x25s/side\n'
            'Saturday: Full-body light resistance 3x12 (goblet squats, chest press, lat pulldown)\n'
            'Sunday: Rest day and gentle full-body stretching (15 mins)'
        ),
    },
    {
        'goal': 'weight_loss',
        'bmi_category': 'Normal',
        'title': 'Lean Fat Burn & Conditioning Plan (Normal BMI)',
        'daily_calories': 1750,
        'diet_plan': (
            'Breakfast: Vegetable omelette (2 eggs + spinach + tomato) with 1 bran chapati and unsweetened tea\n'
            'Lunch: 120g tandoori chicken tikka, 1 cup brown rice, and mint-cucumber salad\n'
            'Dinner: 1 bowl masoor daal with 1 small whole-wheat roti and sauteed bhindi (minimal oil)\n'
            'Snacks: 1 glass salted lassi (low-fat dahi) and 30g roasted chana'
        ),
        'workout_plan': (
            'Monday: HIIT cardio 20 mins (30s fast/60s walk) + Push-ups 3x12, Plank 3x40s\n'
            'Tuesday: Goblet squats 4x12, Romanian deadlifts 3x12, Walking lunges 3x12/leg\n'
            'Wednesday: Steady-state brisk walk or jog 30 mins + Russian twists 3x20\n'
            'Thursday: Dumbbell bench press 3x12, Bent-over rows 3x12, Lateral raises 3x15\n'
            'Friday: Circuit training 4 rounds (jumping jacks 30s, kettlebell swings 15, burpees 10)\n'
            'Saturday: 35 mins outdoor brisk walk or cycling + core stability (leg raises 3x15)\n'
            'Sunday: Rest day and hydration focus (8-10 glasses water)'
        ),
    },
    {
        'goal': 'weight_loss',
        'bmi_category': 'Overweight',
        'title': 'Metabolic Fat Loss & Portion Control Plan (Overweight)',
        'daily_calories': 1550,
        'diet_plan': (
            'Breakfast: 1 bowl oats cooked in skim milk with chia seeds and 5 almonds + 1 boiled egg\n'
            'Lunch: 1 cup chana daal, 1 whole-wheat chapati, grilled chicken seekh kabab (2 pcs), and salad\n'
            'Dinner: 150g grilled fish or low-oil chicken karahi with steamed cauliflower and 1/2 roti\n'
            'Snacks: 1 bowl sugar-free fruit chaat (papaya, apple, orange) + 1 cup green tea'
        ),
        'workout_plan': (
            'Monday: Brisk walk 30 mins + Bodyweight squats 3x15, Wall/knee push-ups 3x12\n'
            'Tuesday: Dumbbell rows 3x12, Shoulder press 3x12, Standing calf raises 3x15, Plank 3x35s\n'
            'Wednesday: Low-impact cardio (stationary bike or brisk walk) 35 mins\n'
            'Thursday: Step-ups 3x12/leg, Glute bridges 3x15, Resistance band chest press 3x15\n'
            'Friday: Interval walk 30 mins (2 mins moderate / 1 min brisk) + Seated torso twists 3x20\n'
            'Saturday: Full-body light circuit 3x12 (squats, rows, bicep curls, overhead triceps)\n'
            'Sunday: Complete rest day and light stretching'
        ),
    },
    {
        'goal': 'weight_loss',
        'bmi_category': 'Obese',
        'title': 'Joint-Friendly Steady Fat Loss Plan (Obese)',
        'daily_calories': 1450,
        'diet_plan': (
            'Breakfast: 2 egg whites + 1 whole egg scramble with onions/tomatoes and 1 thin chapati\n'
            'Lunch: 1.5 cups mixed vegetable & moong daal soup, 100g grilled chicken, large kachumber salad\n'
            'Dinner: Baked/grilled chicken tikka (130g) with stir-fried lauki/tori and cucumber raita\n'
            'Snacks: 1 glass thin namkeen lassi (no sugar) and 1 medium guava or apple'
        ),
        'workout_plan': (
            'Monday: Comfortable-pace walk 25 mins + Seated leg extensions 3x12, Wall push-ups 3x12\n'
            'Tuesday: Seated dumbbell curls 3x12, Seated shoulder press 3x12, Band pull-aparts 3x15\n'
            'Wednesday: Water walk, cycling, or flat-surface walk 30 mins + deep breathing\n'
            'Thursday: Chair squats 3x12, Standing marches 3x30s, Glute squeezes 3x15\n'
            'Friday: Brisk walk 30 mins (split into two 15-min sessions if needed)\n'
            'Saturday: Upper-body resistance band routine 3x12 + gentle ankle & shoulder mobility\n'
            'Sunday: Rest day and recovery walk (10 mins easy)'
        ),
    },
    {
        'goal': 'muscle_gain',
        'bmi_category': 'Underweight',
        'title': 'Healthy Mass & Strength Builder (Underweight)',
        'daily_calories': 2700,
        'diet_plan': (
            'Breakfast: 3-egg paratha (light ghee) or 2 chapatis with 3-egg bhurji + 1 glass sweet banana lassi\n'
            'Lunch: 1.5 cups chicken biryani or brown rice with 150g chicken karahi, 1 cup daal, and raita\n'
            'Dinner: 2 whole-wheat rotis, 180g palak chicken or beef qeema, and mixed vegetable salad\n'
            'Snacks: 1 bowl fruit chaat with yogurt + 40g roasted peanuts & dates'
        ),
        'workout_plan': (
            'Monday: Chest & Triceps - Barbell/Dumbbell bench press 4x8-10, Incline press 3x10, Tricep dips 3x10\n'
            'Tuesday: Back & Biceps - Lat pulldown 4x10, Seated cable/dumbbell rows 4x10, Bicep curls 3x12\n'
            'Wednesday: Active rest - 15 mins light walk + foam rolling and mobility\n'
            'Thursday: Legs - Barbell or goblet squats 4x8-10, Leg press 3x12, Calf raises 4x15\n'
            'Friday: Shoulders & Core - Overhead press 4x10, Lateral raises 3x15, Hanging knee raises 3x12\n'
            'Saturday: Compound full-body pump - Deadlifts 3x8, Push-ups 3x15, Pull-ups/assisted 3x8\n'
            'Sunday: Complete rest day for muscle recovery and growth'
        ),
    },
    {
        'goal': 'muscle_gain',
        'bmi_category': 'Normal',
        'title': 'Lean Hypertrophy & Power Plan (Normal BMI)',
        'daily_calories': 2450,
        'diet_plan': (
            'Breakfast: 3 boiled eggs (2 whole, 1 white), 2 multigrain chapatis, and 1 cup milk tea/coffee\n'
            'Lunch: 180g grilled chicken or beef boti, 1.5 cups boiled rice, 1 cup masoor daal, and salad\n'
            'Dinner: 180g low-oil chicken karahi, 2 whole-wheat rotis, and cucumber dahi raita\n'
            'Snacks: 1 glass plain dahi lassi + 30g roasted chana and 1 banana pre-workout'
        ),
        'workout_plan': (
            'Monday: Upper Push - Bench press 4x10, Overhead dumbbell press 3x10, Tricep pushdowns 3x12\n'
            'Tuesday: Lower Body - Squats 4x8-10, Romanian deadlifts 3x10, Walking lunges 3x12/leg\n'
            'Wednesday: Upper Pull - Pull-ups or lat pulldowns 4x10, Barbell rows 4x10, Hammer curls 3x12\n'
            'Thursday: Core & Conditioning - 20 mins incline treadmill walk + Plank 3x45s, Leg raises 3x15\n'
            'Friday: Hypertrophy Chest & Back - Incline dumbbell press 3x12, Cable rows 3x12, Face pulls 3x15\n'
            'Saturday: Legs & Shoulders - Leg press 3x12, Lateral raises 4x15, Hamstring curls 3x12\n'
            'Sunday: Rest day and sleep 7-8 hours'
        ),
    },
    {
        'goal': 'muscle_gain',
        'bmi_category': 'Overweight',
        'title': 'Body Recomposition: Muscle Up, Fat Down (Overweight)',
        'daily_calories': 2100,
        'diet_plan': (
            'Breakfast: 3 egg-white + 1 whole egg omelette with 1 whole-wheat chapati and green tea\n'
            'Lunch: 180g grilled chicken tikka, 1 cup chana daal, 1 small roti, and kachumber salad\n'
            'Dinner: 180g grilled fish or lean chicken qeema with sauteed broccoli/beans and raita\n'
            'Snacks: 1 cup low-fat dahi with 1 tbsp flaxseeds + 1 bowl sugar-free fruit chaat'
        ),
        'workout_plan': (
            'Monday: Full Body Strength A - Goblet squats 4x10, Dumbbell bench press 4x10, Rows 4x10\n'
            'Tuesday: Cardio & Core - 25 mins brisk incline walk + Plank 3x40s, Dead bug 3x12\n'
            'Wednesday: Full Body Strength B - Romanian deadlifts 3x10, Overhead press 3x10, Lat pulldown 4x10\n'
            'Thursday: Active recovery - 30 mins cycling or easy walk + shoulder mobility\n'
            'Friday: Upper/Lower Superset - Lunges 3x10/leg, Push-ups 3x12, Hammer curls 3x12\n'
            'Saturday: Metabolic conditioning - Kettlebell swings 4x15, Farmer carries 4x30m, 15 mins walk\n'
            'Sunday: Rest day and hydration'
        ),
    },
    {
        'goal': 'muscle_gain',
        'bmi_category': 'Obese',
        'title': 'Foundational Strength & Lean Recomposition (Obese)',
        'daily_calories': 1950,
        'diet_plan': (
            'Breakfast: 2 boiled eggs + 2 egg whites, 1 bran chapati, and unsweetened lassi\n'
            'Lunch: 160g chicken breast tikka, 1 cup moong daal, large cucumber-tomato salad\n'
            'Dinner: 160g lean chicken karahi (1 tsp oil), 1 small chapati, and steamed mixed vegetables\n'
            'Snacks: 30g roasted chana + 1 apple or pear'
        ),
        'workout_plan': (
            'Monday: Machine/Dumbbell Upper - Chest press 3x12, Seated row 3x12, Bicep curls 3x12\n'
            'Tuesday: 25 mins flat brisk walk + Seated calf raises 3x15, Core bracing 3x30s\n'
            'Wednesday: Lower Strength - Box/chair squats 3x12, Leg press 3x12, Glute bridges 3x15\n'
            'Thursday: Easy 25 mins stationary bike or walk + upper-back stretches\n'
            'Friday: Push & Pull - Shoulder press 3x12, Lat pulldown 3x12, Tricep rope pushdowns 3x12\n'
            'Saturday: 30 mins brisk walk + Farmers walk with light dumbbells 3x25m\n'
            'Sunday: Rest day'
        ),
    },
    {
        'goal': 'maintenance',
        'bmi_category': 'Underweight',
        'title': 'Nourish & Maintain Energy Plan (Underweight)',
        'daily_calories': 2300,
        'diet_plan': (
            'Breakfast: 2-egg omelette with cheese, 2 whole-wheat chapatis, and 1 cup milk tea\n'
            'Lunch: 1 cup daal chawal (lentils & rice) with 120g chicken qeema and kachumber salad\n'
            'Dinner: 150g chicken karahi, 2 rotis, and 1 small bowl dahi raita\n'
            'Snacks: 1 glass sweet/salted lassi + 1 bowl fruit chaat with nuts'
        ),
        'workout_plan': (
            'Monday: Bodyweight squats 3x12, Push-ups 3x10, Dumbbell rows 3x12\n'
            'Tuesday: 20 mins easy jog or cycling + Plank 3x30s, Glute bridges 3x15\n'
            'Wednesday: Yoga and full-body mobility flow (25 mins)\n'
            'Thursday: Dumbbell shoulder press 3x12, Lunges 3x10/leg, Bicep curls 3x12\n'
            'Friday: Light cardio 20 mins + Bird-dog 3x12, Side plank 3x25s/side\n'
            'Saturday: Recreational sport or 30 mins brisk outdoor walk\n'
            'Sunday: Rest day'
        ),
    },
    {
        'goal': 'maintenance',
        'bmi_category': 'Normal',
        'title': 'Balanced Everyday Fitness & Wellness Plan (Normal BMI)',
        'daily_calories': 2050,
        'diet_plan': (
            'Breakfast: 2 boiled eggs, 1 whole-wheat chapati, 1 tsp butter, and 1 cup chai (low sugar)\n'
            'Lunch: 1 cup masoor daal, 1 chapati, 120g grilled chicken, and fresh salad\n'
            'Dinner: 140g home-style chicken karahi (moderate oil), 1.5 rotis, and mint raita\n'
            'Snacks: 1 glass namkeen lassi + 1 bowl fresh fruit chaat'
        ),
        'workout_plan': (
            'Monday: 30 mins brisk walk/jog + Push-ups 3x12, Squats 3x15, Plank 3x40s\n'
            'Tuesday: Upper-body dumbbells - Shoulder press 3x12, Rows 3x12, Tricep dips 3x12\n'
            'Wednesday: 30 mins cycling or swimming + core stability (Dead bug 3x12)\n'
            'Thursday: Lower-body & balance - Lunges 3x12/leg, Romanian deadlifts 3x12, Calf raises 3x15\n'
            'Friday: Full-body circuit 3 rounds (jumping jacks 30s, goblet squats 12, rows 12)\n'
            'Saturday: Outdoor hike, cricket/badminton, or 40 mins brisk walk\n'
            'Sunday: Rest day and light stretching'
        ),
    },
    {
        'goal': 'maintenance',
        'bmi_category': 'Overweight',
        'title': 'Active Maintenance & Stamina Plan (Overweight)',
        'daily_calories': 1850,
        'diet_plan': (
            'Breakfast: 1 bowl vegetable oats or 2 eggs with 1 bran chapati and green tea\n'
            'Lunch: 1 cup chana daal, 1 chapati, 120g tandoori chicken, and kachumber salad\n'
            'Dinner: 140g grilled fish or palak chicken (low oil) with 1 roti and cucumber raita\n'
            'Snacks: 30g roasted chana + 1 glass thin lassi or 1 apple'
        ),
        'workout_plan': (
            'Monday: 30 mins brisk walk + Bodyweight squats 3x12, Incline push-ups 3x12\n'
            'Tuesday: Dumbbell rows 3x12, Overhead press 3x12, Plank 3x35s\n'
            'Wednesday: 30 mins stationary bike or brisk walk + hamstring stretching\n'
            'Thursday: Step-ups 3x12/leg, Glute bridges 3x15, Band pull-aparts 3x15\n'
            'Friday: 25 mins interval walk + Standing torso twists 3x20\n'
            'Saturday: Full-body light strength 3x12 + 15 mins cool-down walk\n'
            'Sunday: Rest day'
        ),
    },
    {
        'goal': 'maintenance',
        'bmi_category': 'Obese',
        'title': 'Daily Mobility & Health Stabilization Plan (Obese)',
        'daily_calories': 1750,
        'diet_plan': (
            'Breakfast: 2 boiled eggs with 1 whole-wheat chapati and 1 cup unsweetened tea\n'
            'Lunch: 1 cup moong daal, 1 small roti, 120g grilled chicken, and large green salad\n'
            'Dinner: 140g low-oil chicken karahi with mixed seasonal sabzi and cucumber raita\n'
            'Snacks: 1 bowl sugar-free fruit chaat + 1 glass thin namkeen lassi'
        ),
        'workout_plan': (
            'Monday: 25 mins flat walk + Wall push-ups 3x12, Chair squats 3x10\n'
            'Tuesday: Seated dumbbell curls 3x12, Seated shoulder press 3x12, Ankle circles 3x15\n'
            'Wednesday: 25 mins gentle cycling or walking + deep breathing exercises\n'
            'Thursday: Seated band rows 3x12, Glute bridges 3x12, Standing marches 3x30s\n'
            'Friday: 30 mins comfortable walk (continuous or split into two walks)\n'
            'Saturday: Light upper-body mobility & stretching (20 mins) + 15 mins walk\n'
            'Sunday: Complete rest day'
        ),
    },
]

EXERCISE_VIDEOS = {
    'Bench press': 'https://www.youtube.com/watch?v=4Y2ZdHCOXok',
    'Barbell bench press': 'https://www.youtube.com/watch?v=4Y2ZdHCOXok',
    'Dumbbell bench press': 'https://www.youtube.com/watch?v=5Y3VZsLb1Ys',
    'Barbell/Dumbbell bench press': 'https://www.youtube.com/watch?v=4Y2ZdHCOXok',
    'Bodyweight squats': 'https://www.youtube.com/watch?v=8uoaYwS6iFM',
    'Squats': 'https://www.youtube.com/watch?v=8uoaYwS6iFM',
    'Goblet squats': 'https://www.youtube.com/watch?v=Mu7aVOjEBdA',
    'Barbell or goblet squats': 'https://www.youtube.com/watch?v=Mu7aVOjEBdA',
    'Chair squats': 'https://www.youtube.com/watch?v=GIz1C3yfE1s',
    'Push-ups': 'https://www.youtube.com/watch?v=WDIpL0pjun0',
    'Incline push-ups': 'https://www.youtube.com/watch?v=cfns5VDVVvk',
    'Wall push-ups': 'https://www.youtube.com/watch?v=wIPJvBQs7RA',
    'Wall/knee push-ups': 'https://www.youtube.com/watch?v=wIPJvBQs7RA',
    'Plank': 'https://www.youtube.com/watch?v=6LqqeBtFn9M',
    'Dead bug': 'https://www.youtube.com/watch?v=GbSC02oU3To',
    'Bicycle crunches': 'https://www.youtube.com/watch?v=eqg47ZuGZXQ',
    'Dumbbell shoulder press': 'https://www.youtube.com/watch?v=rO_iEImwHyo',
    'Light dumbbell shoulder press': 'https://www.youtube.com/watch?v=rO_iEImwHyo',
    'Seated shoulder press': 'https://www.youtube.com/watch?v=t-hqRPjpaw8',
    'Overhead dumbbell press': 'https://www.youtube.com/watch?v=Did01dFR3Lk',
    'Dumbbell rows': 'https://www.youtube.com/watch?v=dFzUjzfih7k',
    'Rows': 'https://www.youtube.com/watch?v=dFzUjzfih7k',
    'Bent-over rows': 'https://www.youtube.com/watch?v=qXrTDQG1oUQ',
    'Barbell rows': 'https://www.youtube.com/watch?v=qXrTDQG1oUQ',
    'Cable rows': 'https://www.youtube.com/watch?v=vwHG9Jfu4sw',
    'Seated cable/dumbbell rows': 'https://www.youtube.com/watch?v=vwHG9Jfu4sw',
    'Seated row': 'https://www.youtube.com/watch?v=vwHG9Jfu4sw',
    'Bicep curls': 'https://www.youtube.com/watch?v=XE_pHwbst04',
    'Seated dumbbell curls': 'https://www.youtube.com/watch?v=BsULGO70tcU',
    'Lat pulldown': 'https://www.youtube.com/watch?v=SALxEARiMkw',
    'Pull-ups/assisted': 'https://www.youtube.com/watch?v=eGo4IYlbE5g',
    'Deadlifts': 'https://www.youtube.com/watch?v=XxWcirHIwVo',
    'Romanian deadlifts': 'https://www.youtube.com/watch?v=3VXmecChYYM',
    'Lunges': 'https://www.youtube.com/watch?v=1cS-6KsJW9g',
    'Walking lunges': 'https://www.youtube.com/watch?v=hNHnSC_KXOI',
    'Glute bridges': 'https://www.youtube.com/watch?v=Q_Bpj91Yiis',
    'Tricep dips': 'https://www.youtube.com/watch?v=MJohN70XUV0',
    'Tricep pushdowns': 'https://www.youtube.com/watch?v=-zLyUAo1gMw',
    'Tricep rope pushdowns': 'https://www.youtube.com/watch?v=-zLyUAo1gMw',
    'Calf raises': 'https://www.youtube.com/watch?v=eMTy3qylqnE',
    'Standing calf raises': 'https://www.youtube.com/watch?v=eMTy3qylqnE',
    'Seated calf raises': 'https://www.youtube.com/watch?v=BxfKOyI8sUg',
    'Step-ups': 'https://www.youtube.com/watch?v=wfhXnLILqdk',
    'Kettlebell swings': 'https://www.youtube.com/watch?v=bDCeXbMJVNs',
    'Face pulls': 'https://www.youtube.com/watch?v=0Po47vvj9g4',
    'Band pull-aparts': 'https://www.youtube.com/watch?v=stwYTTPXubo',
    'Leg press': 'https://www.youtube.com/watch?v=K5n2vg3oZa4',
    'Seated leg extensions': 'https://www.youtube.com/watch?v=OFgG6OjiT4Q',
    'Leg raises': 'https://www.youtube.com/watch?v=dGKbTKLnym4',
    'Hanging knee raises': 'https://www.youtube.com/watch?v=l7OroezzX9k',
    'Russian twists': 'https://www.youtube.com/watch?v=wkD8rjkodUI',
    'Mountain climbers': 'https://www.youtube.com/watch?v=cnyTQDSE884',
    'Farmer carries': 'https://www.youtube.com/watch?v=z7E_YU9P1jU',
    'Farmers walk with light dumbbells': 'https://www.youtube.com/watch?v=NH7Xv-7NQNQ',
    'Bird-dog': 'https://www.youtube.com/watch?v=xEDnlOxeJH4',
    'Ankle circles': 'https://www.youtube.com/watch?v=mzTQGYGI0Ng',
    'Standing marches': 'https://www.youtube.com/watch?v=xom-st-GwW4',
    'Hamstring curls': 'https://www.youtube.com/watch?v=oWu8RxtWdGE',
    'Box/chair squats': 'https://www.youtube.com/watch?v=GIz1C3yfE1s',
    'Chest press': 'https://www.youtube.com/watch?v=P8Hx90LdGH4',
    'Core bracing': 'https://www.youtube.com/watch?v=J_2ImNPjxtc',
    'Glute squeezes': 'https://www.youtube.com/watch?v=IvQZx10pCVI',
    'Hammer curls': 'https://www.youtube.com/watch?v=8XLxfXROrTo',
    'Incline dumbbell press': 'https://www.youtube.com/watch?v=OC7Qs_SAO2E',
    'Incline press': 'https://www.youtube.com/watch?v=SrqOu55lrYU',
    'Lateral raises': 'https://www.youtube.com/watch?v=XPPfnSEATJA',
    'Overhead press': 'https://www.youtube.com/watch?v=KP1sYz2VICk',
    'Overhead triceps': 'https://www.youtube.com/watch?v=fYqswDVbJDg',
    'Pull-ups or lat pulldowns': 'https://www.youtube.com/watch?v=eGo4IYlbE5g',
    'Resistance band chest press': 'https://www.youtube.com/watch?v=Rn-hf5iauTc',
    'Seated band rows': 'https://www.youtube.com/watch?v=ovn27-bSHj4',
    'Seated torso twists': 'https://www.youtube.com/watch?v=sJvKL6BU_I4',
    'Shoulder press': 'https://www.youtube.com/watch?v=vlFGTI5JzjI',
    'Side plank': 'https://www.youtube.com/watch?v=NXr4Fw8q60o',
    'Standing torso twists': 'https://www.youtube.com/watch?v=h6XyzlM8m24',
    'Full-body light strength': 'https://www.youtube.com/watch?v=0yYiErHenzs',
    'Upper-body resistance band routine': 'https://www.youtube.com/watch?v=yx9u31IvozM',
    'Burpees': 'https://www.youtube.com/watch?v=G2hv_NYhM-A',
    'Jumping jacks': 'https://www.youtube.com/watch?v=uLVt6u15L98',
    'Deep breathing': 'https://www.youtube.com/watch?v=acUZdGd_3Dg',
    'Deep breathing exercises': 'https://www.youtube.com/watch?v=acUZdGd_3Dg',
    'Foam rolling and mobility': 'https://www.youtube.com/watch?v=6Rp4c62fbVw',
    'Hamstring & hip mobility': 'https://www.youtube.com/watch?v=-8iDlDy9Ook',
    'Hamstring and hip mobility': 'https://www.youtube.com/watch?v=-8iDlDy9Ook',
    'Hamstring stretching': 'https://www.youtube.com/watch?v=-8iDlDy9Ook',
    'Gentle ankle and shoulder mobility': 'https://www.youtube.com/watch?v=2IcWJobNDck',
    'Shoulder mobility': 'https://www.youtube.com/watch?v=2IcWJobNDck',
    'Upper-back stretches': 'https://www.youtube.com/watch?v=2IcWJobNDck',
    'Yoga and full-body mobility flow': 'https://www.youtube.com/watch?v=2IcWJobNDck',
    'Cricket/badminton': 'https://www.youtube.com/watch?v=UxX4IQL03UU',
    'Cycling': 'https://www.youtube.com/watch?v=HY6ut9OaAHI',
    'Water walk': 'https://www.youtube.com/watch?v=ZgxniVfKT4I',
    'Brisk walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    '15 mins walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    '15 mins light walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    '15 mins cool-down walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Brisk walk 20 mins': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Brisk walk 30 mins': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Brisk walk 30 mins (split into two 15-min sessions if needed)': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    '30 mins comfortable walk (continuous or split into two walks)': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Comfortable-pace walk 25 mins': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    '25 mins brisk incline walk': 'https://www.youtube.com/watch?v=vdsaHSr1H_E',
    '25 mins flat brisk walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    '20 mins incline treadmill walk': 'https://www.youtube.com/watch?v=vdsaHSr1H_E',
    '25 mins interval walk': 'https://www.youtube.com/watch?v=ucZ3vyiH3ZQ',
    'Interval walk': 'https://www.youtube.com/watch?v=ucZ3vyiH3ZQ',
    'Steady-state brisk walk or jog': 'https://www.youtube.com/watch?v=_kGESn8ArrU',
    '30 mins brisk walk/jog': 'https://www.youtube.com/watch?v=_kGESn8ArrU',
    '20 mins easy jog or cycling': 'https://www.youtube.com/watch?v=_kGESn8ArrU',
    '30 mins cycling or easy walk': 'https://www.youtube.com/watch?v=HY6ut9OaAHI',
    '25 mins cycling or brisk walk': 'https://www.youtube.com/watch?v=HY6ut9OaAHI',
    '30 mins cycling or swimming': 'https://www.youtube.com/watch?v=HY6ut9OaAHI',
    '30 mins stationary bike or brisk walk': 'https://www.youtube.com/watch?v=rEqRmKAQ5xM',
    'Easy 25 mins stationary bike or walk': 'https://www.youtube.com/watch?v=rEqRmKAQ5xM',
    '25 mins flat walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    '25 mins gentle cycling or walking': 'https://www.youtube.com/watch?v=HY6ut9OaAHI',
    '35 mins outdoor brisk walk or cycling': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Low-impact cardio (stationary bike or brisk walk)': 'https://www.youtube.com/watch?v=rEqRmKAQ5xM',
    'Light cardio': 'https://www.youtube.com/watch?v=rEqRmKAQ5xM',
    'Outdoor hike': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Recreational sport or 30 mins brisk outdoor walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Or 40 mins brisk walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Or flat-surface walk 30 mins': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Core stability (Dead bug)': 'https://www.youtube.com/watch?v=GbSC02oU3To',
    'Core stability (leg raises)': 'https://www.youtube.com/watch?v=dGKbTKLnym4',
    'Gentle ankle & shoulder mobility': 'https://www.youtube.com/watch?v=2IcWJobNDck',
    'Light upper-body mobility & stretching': 'https://www.youtube.com/watch?v=OcDhmXXgi8Q',
    'Walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Light walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Cool-down walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Comfortable walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Flat brisk walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Flat walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Cycling or brisk walk': 'https://www.youtube.com/watch?v=HY6ut9OaAHI',
    'Cycling or swimming': 'https://www.youtube.com/watch?v=HY6ut9OaAHI',
    'Or brisk walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'Or flat-surface walk': 'https://www.youtube.com/watch?v=wQrV75N2BrI',
    'HIIT cardio': 'https://www.youtube.com/watch?v=bkhgiktiloQ',
    'Active recovery: Gentle stretching or an easy walk': 'https://www.youtube.com/watch?v=COO2S7lPBzA',
}


class Command(BaseCommand):
    help = 'Create default plans and curated calorie-estimated meal choices'

    def handle(self, *_args, **options):
        created_plans = 0
        skipped = 0

        for data in PLANS:
            plan, was_created = Plan.objects.get_or_create(
                goal=data['goal'],
                bmi_category=data['bmi_category'],
                defaults={
                    'title': data['title'],
                    'daily_calories': data['daily_calories'],
                    'diet_plan': data['diet_plan'],
                    'workout_plan': data['workout_plan'],
                },
            )
            if was_created:
                created_plans += 1
            else:
                skipped = skipped + 1

            options_by_type = {**MEAL_OPTIONS[plan.goal], 'snack': SNACK_OPTIONS}
            for meal_type, options in options_by_type.items():
                for position, (title, description, calories) in enumerate(options, start=1):
                    MealOption.objects.update_or_create(
                        plan=plan,
                        meal_type=meal_type,
                        position=position,
                        defaults={
                            'title': title,
                            'description': description,
                            'calories': calories,
                        },
                    )

        for exercise_name, video_url in EXERCISE_VIDEOS.items():
            ExerciseVideo.objects.update_or_create(
                exercise_key=normalize_exercise_video_name(exercise_name),
                defaults={'exercise_name': exercise_name, 'video_url': video_url},
            )

        self.stdout.write(self.style.SUCCESS(
            f'Done: {created_plans} plan(s) created, {skipped} already existed; meal options and exercise videos are up to date.'
        ))
