"""Calibrate existing meal estimates against each plan's daily calorie target."""

import math

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from tracker.models import MealOption, Plan


SNACK_ESTIMATES = {
    'Fresh fruit and plain yogurt': (
        180,
        'One medium fruit with 1 cup plain yogurt. Serving size and calories are estimates; '
        'the portion is adjusted for this plan.',
    ),
    'Roasted chickpeas and cucumber': (
        200,
        '1/2 cup roasted chickpeas with 1 cup cucumber. Serving size and calories are estimates; '
        'the portion is adjusted for this plan.',
    ),
    'Seasonal fruit with nuts': (
        220,
        'One medium seasonal fruit with 15 g mixed nuts. Serving size and calories are estimates; '
        'the portion is adjusted for this plan.',
    ),
}

MEAL_TYPES = ('breakfast', 'lunch', 'dinner', 'snack')


class Command(BaseCommand):
    help = 'Estimate missing snack calories and calibrate existing meal options per plan.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--apply',
            action='store_true',
            help='Write the reported calorie estimates to existing meal option rows.',
        )

    def handle(self, *args, **options):
        plans = list(Plan.objects.prefetch_related('meal_options').order_by('goal', 'bmi_category'))
        if not plans:
            raise CommandError('No plans were found; no meal estimates were changed.')

        updates = []
        report_rows = []
        for plan in plans:
            options_by_type = {meal_type: [] for meal_type in MEAL_TYPES}
            for option in plan.meal_options.all():
                options_by_type[option.meal_type].append(option)

            missing_slots = [slot for slot in MEAL_TYPES if not options_by_type[slot]]
            if missing_slots:
                raise CommandError(
                    f'{plan.title} has no options for: {", ".join(missing_slots)}.'
                )
            if plan.daily_calories <= 0:
                raise CommandError(f'{plan.title} has an invalid daily calorie target.')

            missing_count = sum(
                option.calories is None
                for meal_options in options_by_type.values()
                for option in meal_options
            )
            known_options = {
                meal_type: [option for option in meal_options if option.calories is not None]
                for meal_type, meal_options in options_by_type.items()
            }
            before_high = sum(
                max(option.calories for option in meal_options)
                for meal_options in known_options.values()
                if meal_options
            )
            before_low = sum(
                min(option.calories for option in meal_options)
                for meal_options in known_options.values()
                if meal_options
            )

            base_calories = {}
            for option in options_by_type['snack']:
                estimate = SNACK_ESTIMATES.get(option.title)
                if option.calories is None:
                    if estimate is None:
                        raise CommandError(
                            f'Missing a snack estimate for "{option.title}" in {plan.title}.'
                        )
                    base_calories[option.pk] = estimate[0]
                else:
                    base_calories[option.pk] = option.calories
                if estimate:
                    option.description = estimate[1]

            for meal_type in ('breakfast', 'lunch', 'dinner'):
                for option in options_by_type[meal_type]:
                    if option.calories is None:
                        raise CommandError(
                            f'Missing a {meal_type} estimate for "{option.title}" in {plan.title}.'
                        )
                    base_calories[option.pk] = option.calories

            base_high = sum(
                max(base_calories[option.pk] for option in meal_options)
                for meal_options in options_by_type.values()
            )
            if not base_high:
                raise CommandError(f'{plan.title} has no usable calorie estimates.')

            multiplier = plan.daily_calories * 0.98 / base_high
            adjusted = {
                option.pk: max(1, round(base_calories[option.pk] * multiplier))
                for meal_options in options_by_type.values()
                for option in meal_options
            }
            after_high = sum(
                max(adjusted[option.pk] for option in meal_options)
                for meal_options in options_by_type.values()
            )
            minimum_high = math.ceil(plan.daily_calories * 0.95)
            if after_high < minimum_high:
                highest_snack = max(
                    options_by_type['snack'],
                    key=lambda option: adjusted[option.pk],
                )
                adjusted[highest_snack.pk] += minimum_high - after_high

            after_high = sum(
                max(adjusted[option.pk] for option in meal_options)
                for meal_options in options_by_type.values()
            )
            after_low = sum(
                min(adjusted[option.pk] for option in meal_options)
                for meal_options in options_by_type.values()
            )
            if after_high < plan.daily_calories * 0.95 or after_low < plan.daily_calories * 0.75:
                raise CommandError(
                    f'Calibrated choices for {plan.title} do not meet the required calorie range.'
                )

            for meal_options in options_by_type.values():
                for option in meal_options:
                    option.calories = adjusted[option.pk]
                    updates.append(option)
            report_rows.append(
                (plan.title, plan.daily_calories, before_low, before_high, missing_count, after_low, after_high)
            )

        if options['apply']:
            with transaction.atomic():
                MealOption.objects.bulk_update(updates, ('calories', 'description'))
            mode = 'applied'
        else:
            mode = 'dry run; pass --apply to save'

        self.stdout.write(f'Meal estimate calibration ({mode})')
        self.stdout.write(
            'Plan | target | before known low-high (missing) | after low-high'
        )
        for title, target, before_low, before_high, missing, after_low, after_high in report_rows:
            self.stdout.write(
                f'{title} | {target} kcal | {before_low}-{before_high} kcal '
                f'({missing} missing) | {after_low}-{after_high} kcal'
            )
        if options['apply']:
            self.stdout.write(f'Updated {len(updates)} existing meal option rows; no rows were created or deleted.')
