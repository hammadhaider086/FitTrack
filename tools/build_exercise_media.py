#!/usr/bin/env python
"""Build licensed exercise demos from a local free-exercise-db clone."""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any


MANUAL_OVERRIDES = {
    'barbell dumbbell bench press': ('Barbell Bench Press - Medium Grip', 'Dumbbell Bench Press'),
    'brisk walk': 'Walking, Treadmill',
    'brisk walk jog': 'Trail Running/Walking',
    'barbell rows': 'Bent Over Barbell Row',
    'bench press': 'Barbell Bench Press - Medium Grip',
    'bent over rows': 'Bent Over Barbell Row',
    'bicep curls': 'Dumbbell Bicep Curl',
    'brisk incline walk': 'Walking, Treadmill',
    'calf raises': 'Standing Calf Raises',
    'cable rows': ('Seated Cable Rows',),
    'box chair squats': 'Chair Squat',
    'chest press': 'Cable Chest Press',
    'comfortable walk': 'Walking, Treadmill',
    'comfortable pace walk': 'Walking, Treadmill',
    'cool down walk': 'Walking, Treadmill',
    'cycling': 'Bicycling',
    'cycling or brisk walk': 'Bicycling',
    'cycling or easy walk': 'Bicycling',
    'cycling or swimming': 'Bicycling',
    'deadlifts': 'Barbell Deadlift',
    'dumbbell rows': 'Bent Over Two-Dumbbell Row',
    'easy jog or cycling': 'Bicycling',
    'farmer carries': "Farmer's Walk",
    'farmers walk with light dumbbells': "Farmer's Walk",
    'flat brisk walk': 'Walking, Treadmill',
    'flat surface walk': 'Walking, Treadmill',
    'flat walk': 'Walking, Treadmill',
    'gentle cycling or walking': 'Bicycling',
    'gentle stretching or an easy walk': 'Walking, Treadmill',
    'glute bridges': 'Barbell Glute Bridge',
    'hamstring stretching': 'Hamstring Stretch',
    'hamstring curls': ('Seated Leg Curl', 'Lying Leg Curls'),
    'incline press': 'Incline Dumbbell Press',
    'incline treadmill walk': 'Walking, Treadmill',
    'interval walk': 'Walking, Treadmill',
    'kettlebell swings': 'One-Arm Kettlebell Swings',
    'lat pulldown': 'Wide-Grip Lat Pulldown',
    'lateral raises': 'Side Lateral Raise',
    'leg raises': ('Lying Leg Raise', 'Hanging Leg Raise'),
    'light dumbbell shoulder press': 'Dumbbell Shoulder Press',
    'light walk': 'Walking, Treadmill',
    'overhead dumbbell press': 'Seated Dumbbell Press',
    'overhead press': 'Barbell Shoulder Press',
    'pull ups assisted': 'Pullups',
    'pull ups or lat pulldowns': ('Pullups', 'Wide-Grip Lat Pulldown'),
    'recreational sport or brisk outdoor walk': 'Walking, Treadmill',
    'seated cable dumbbell rows': 'Seated Cable Rows',
    'seated leg extensions': 'Leg Extensions',
    'seated row': 'Seated Cable Rows',
    'seated shoulder press': 'Seated Dumbbell Press',
    'seated torso twists': 'Seated Barbell Twist',
    'shoulder mobility': 'Shoulder Circles',
    'shoulder press': 'Barbell Shoulder Press',
    'side plank': 'Side Bridge',
    'squats': ('Barbell Squat', 'Bodyweight Squat'),
    'stationary bike or brisk walk': 'Bicycling, Stationary',
    'steady state brisk walk or jog': 'Trail Running/Walking',
    'tricep dips': 'Dips - Triceps Version',
    'walking lunges': 'Bodyweight Walking Lunge',
    'tricep pushdowns': 'Triceps Pushdown',
    'tricep rope pushdowns': 'Triceps Pushdown',
    'outdoor brisk walk or cycling': 'Bicycling',
    'walk': 'Walking, Treadmill',
}
CARDIO_WORDS = re.compile(r'\b(?:cardio|walk|walking|jog|jogging|run|running|treadmill|jump|jumping)\b', re.I)
CARDIO_CANDIDATE = re.compile(r'\b(?:treadmill|jogging|jog|running|jumping jacks|rope jumping)\b', re.I)
REST_ONLY = re.compile(r'^(?:complete )?rest(?: day)?\b|^complete rest\b', re.I)
SET_REPS = re.compile(
    r'\b\d+\s*[x×]\s*\d+(?:\s*[-–/]\s*\d+)?'
    r'(?:\s*(?:s|sec|secs|reps?|m|metres?|meters?))?'
    r'(?:\s*/\s*(?:leg|side))?\b',
    re.I,
)
DURATION = re.compile(
    r'\b\d+(?:\.\d+)?\s*(?:minutes?|mins?|seconds?|secs?|sec|s|metres?|meters?|m)\b',
    re.I,
)


def normalize_name(value: str) -> str:
    """Strip prescription details without altering the stored exercise name."""
    name = value.strip()
    parenthetical = re.search(r'\(([^()]*)\)', name)
    if parenthetical:
        detail = parenthetical.group(1)
        if re.search(r'\b\d+\s*[x×]\s*\d+', detail, re.I):
            name = detail
        else:
            name = name[:parenthetical.start()] + name[parenthetical.end():]
    name = SET_REPS.sub(' ', name)
    name = DURATION.sub(' ', name)
    name = re.sub(r'\b(?:split into two|continuous or split into two)\b.*$', ' ', name, flags=re.I)
    name = re.sub(r'\s+\d+\s*$', '', name)
    name = re.sub(r'^(?:or|and)\s+', '', name, flags=re.I)
    return ' '.join(re.findall(r'[a-z0-9]+', name.casefold()))


def slugify(value: str) -> str:
    return re.sub(r'[^a-z0-9]+', '_', normalize_name(value)).strip('_')


def load_plan_names(project_root: Path) -> list[str]:
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fittrack.settings')
    sys.path.insert(0, str(project_root))
    import django

    django.setup()

    from tracker.management.commands.seed_plans import PLANS
    from tracker.models import Plan
    from tracker.utils import split_lines, split_workout_exercises

    workout_plans = list(Plan.objects.values_list('workout_plan', flat=True))
    workout_plans.extend(plan['workout_plan'] for plan in PLANS)
    names: dict[str, str] = {}
    for workout_plan in workout_plans:
        for day in split_lines(workout_plan):
            for entry in split_workout_exercises(day['details']):
                normalized = normalize_name(entry)
                if normalized and not REST_ONLY.search(normalized):
                    names.setdefault(normalized, normalized)
    return sorted(names.values())


def related_candidates(name: str, exercises: list[dict[str, Any]]) -> list[tuple[float, dict[str, Any]]]:
    pool = exercises
    if CARDIO_WORDS.search(name):
        related = [
            item for item in exercises
            if CARDIO_CANDIDATE.search(item['name'])
        ]
        if related:
            pool = related
    return sorted(
        (
            (difflib.SequenceMatcher(None, name.casefold(), item['name'].casefold()).ratio(), item)
            for item in pool
        ),
        key=lambda pair: pair[0],
        reverse=True,
    )


def select_match(
    name: str,
    catalogue: list[dict[str, Any]],
    dataset_root: Path,
    threshold: float,
) -> tuple[float, dict[str, Any], bool, str]:
    by_name = {item['name'].casefold(): item for item in catalogue}
    override = MANUAL_OVERRIDES.get(name)
    if override:
        targets = (override,) if isinstance(override, str) else override
        available = []
        for target in targets:
            match = by_name.get(target.casefold())
            if match:
                available.append(match)
                frame_paths = [
                    dataset_root / 'exercises' / image
                    for image in match.get('images', [])[:2]
                ]
                if len(frame_paths) == 2 and all(path.is_file() for path in frame_paths):
                    score = difflib.SequenceMatcher(
                        None,
                        name.casefold(),
                        match['name'].casefold(),
                    ).ratio()
                    return score, match, True, name
        if available:
            match = available[0]
            score = difflib.SequenceMatcher(
                None,
                name.casefold(),
                match['name'].casefold(),
            ).ratio()
            return score, match, True, name
        raise ValueError(f'Manual override targets are missing from catalogue: {targets}')

    query_names = re.split(r'\s+or\s+', name, flags=re.IGNORECASE)
    safe_matches = []
    review_matches = []
    for query_name in query_names:
        candidates = related_candidates(query_name, catalogue)
        if candidates:
            review_matches.append((candidates[0][0], candidates[0][1], query_name))
        for score, candidate in candidates:
            if score >= threshold and semantically_safe(query_name, candidate['name']):
                safe_matches.append((score, candidate, query_name))
                break

    if safe_matches:
        score, match, matched_name = max(safe_matches, key=lambda item: item[0])
        return score, match, False, matched_name
    if review_matches:
        score, match, matched_name = max(review_matches, key=lambda item: item[0])
        return score, match, False, matched_name
    raise ValueError(f'No catalogue candidates found for exercise: {name}')


def canonical_terms(value: str) -> set[str]:
    value = re.sub(r'\b(push|pull)[\s-]+ups?\b', r'\1ups', value.casefold())
    aliases = {
        'biceps': 'bicep',
        'triceps': 'tricep',
        'pushups': 'pushup',
        'pullups': 'pullup',
    }
    terms = []
    for word in re.findall(r'[a-z0-9]+', value):
        word = aliases.get(word, word)
        if word.endswith('ies') and len(word) > 4:
            word = word[:-3] + 'y'
        elif word.endswith(('ches', 'shes', 'sses', 'xes', 'zes')):
            word = word[:-2]
        elif word.endswith('s') and not word.endswith('ss') and len(word) > 3:
            word = word[:-1]
        terms.append(word)
    return set(terms)


def semantically_safe(query: str, candidate: str) -> bool:
    query_terms = canonical_terms(query)
    candidate_terms = canonical_terms(candidate)
    if not query_terms or len(candidate_terms) != len(query_terms):
        return False
    available = list(candidate_terms)
    for query_term in query_terms:
        closest = max(
            (difflib.SequenceMatcher(None, query_term, term).ratio(), term)
            for term in available
        )
        if closest[0] < 0.9:
            return False
        available.remove(closest[1])
    return not available


def load_catalogue(dataset_root: Path) -> tuple[list[dict[str, Any]], Path]:
    license_path = dataset_root / 'LICENSE.md'
    if not license_path.is_file():
        raise FileNotFoundError(f'No LICENSE.md found in dataset: {dataset_root}')
    license_text = license_path.read_text(encoding='utf-8').casefold()
    if 'public domain' not in license_text or 'unlicense' not in license_text:
        raise ValueError('Dataset licence is not confirmed as public domain / Unlicense.')

    catalogue_path = dataset_root / 'dist' / 'exercises.json'
    catalogue = json.loads(catalogue_path.read_text(encoding='utf-8'))
    if not isinstance(catalogue, list):
        raise ValueError(f'Expected an exercise list in {catalogue_path}')
    return catalogue, dataset_root


def make_frames(frame_paths: list[Path], media_dir: Path, slug: str) -> list[str]:
    from PIL import Image

    frames = []
    for source in frame_paths[:2]:
        with Image.open(source) as image:
            converted = image.convert('RGB')
            converted.thumbnail((480, 300), Image.Resampling.LANCZOS)
            canvas = Image.new('RGB', (480, 300), '#F2F0EB')
            canvas.paste(
                converted,
                ((480 - converted.width) // 2, (300 - converted.height) // 2),
            )
            frames.append(canvas)
    if len(frames) != 2:
        raise ValueError(f'Expected two image frames for {slug}')

    media_dir.mkdir(parents=True, exist_ok=True)
    frames[0].save(media_dir / f'{slug}.jpg', format='JPEG', quality=86, optimize=True)
    frame_urls = []
    for index, frame in enumerate(frames, start=1):
        frame_path = media_dir / f'{slug}_frame_{index}.jpg'
        frame.save(frame_path, format='JPEG', quality=86, optimize=True)
        frame_urls.append(f'/static/media/exercises/{frame_path.name}')
    frames[0].save(
        media_dir / f'{slug}.webp',
        format='WEBP',
        save_all=True,
        append_images=frames[1:],
        duration=700,
        loop=0,
        quality=82,
        method=6,
    )
    frames[0].save(
        media_dir / f'{slug}.gif',
        format='GIF',
        save_all=True,
        append_images=frames[1:],
        duration=700,
        loop=0,
        optimize=False,
    )
    return frame_urls


def make_video_poster(media_dir: Path, slug: str, name: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    media_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new('RGB', (480, 300), '#F2F0EB')
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    lines = ['PERSONAL EXERCISE VIDEO']
    words = name.split()
    line = ''
    for word in words:
        candidate = f'{line} {word}'.strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] > 420 and line:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    heights = [draw.textbbox((0, 0), text, font=font)[3] for text in lines]
    top = (300 - sum(heights) - (len(lines) - 1) * 12) // 2
    for text, height in zip(lines, heights):
        bounds = draw.textbbox((0, 0), text, font=font)
        draw.text(((480 - (bounds[2] - bounds[0])) // 2, top), text, fill='#66726B', font=font)
        top += height + 12
    image.save(media_dir / f'{slug}.jpg', format='JPEG', quality=86, optimize=True)


def build_media(project_root: Path, dataset_root: Path, threshold: float) -> None:
    catalogue, dataset_root = load_catalogue(dataset_root)
    names = load_plan_names(project_root)
    media_dir = project_root / 'static' / 'media' / 'exercises'
    media_map: dict[str, dict[str, Any]] = {}
    with_media = []
    without_media = []

    for name in names:
        slug = slugify(name)
        video_path = media_dir / f'{slug}.mp4'
        frame_urls = []
        score, match, manual, matched_name = select_match(
            name,
            catalogue,
            dataset_root,
            threshold,
        )

        accepted = manual or (
            score >= threshold and semantically_safe(matched_name, match['name'])
        )
        label = 'manual' if manual else 'accepted' if accepted else 'review'
        print(f'{name} -> {match["name"]} -> {score:.3f} [{label}]')
        candidates = related_candidates(name, catalogue)
        if CARDIO_WORDS.search(name):
            near = ', '.join(item['name'] for _, item in candidates[:3])
            print(f'  nearest cardio candidates: {near}')
        if not accepted:
            has_source_frames = False
        else:
            frame_paths = [dataset_root / 'exercises' / image for image in match.get('images', [])]
            has_source_frames = len(frame_paths) >= 2 and all(path.is_file() for path in frame_paths[:2])
            if has_source_frames:
                frame_urls = make_frames(frame_paths, media_dir, slug)
            else:
                print(f'  missing source frames for {name}')

        if not has_source_frames and not video_path.is_file():
            without_media.append(name)
            continue
        if not has_source_frames:
            make_video_poster(media_dir, slug, name)

        with_media.append(name)
        media_entry: dict[str, Any] = {
            'anim': f'/static/media/exercises/{slug}.webp' if has_source_frames else '',
            'gif': f'/static/media/exercises/{slug}.gif' if has_source_frames else '',
            'poster': f'/static/media/exercises/{slug}.jpg',
            'frames': frame_urls,
            'primary_muscles': match.get('primaryMuscles', []) if accepted else [],
            'equipment': (match.get('equipment') or '') if accepted else '',
            'steps': match.get('instructions', []) if accepted else [],
            'source': 'free-exercise-db' if accepted else 'personal',
            'alt': f'Two-frame demonstration of {match["name"]}',
        }
        if video_path.is_file():
            media_entry['video'] = f'/static/media/exercises/{slug}.mp4'
            if not accepted:
                media_entry['alt'] = f'Personal video demonstration of {name}'
        media_map[slug] = media_entry

    data_path = project_root / 'static' / 'data' / 'exercise_media.json'
    data_path.parent.mkdir(parents=True, exist_ok=True)
    output = {
        'license': {'name': 'Unlicense', 'source': 'https://github.com/yuhonas/free-exercise-db'},
        'exercises': media_map,
    }
    data_path.write_text(json.dumps(output, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    print(f'\nExercises with media ({len(media_map)}):')
    for name in with_media:
        print(f'  {name}')
    print(f'\nExercises without media ({len(without_media)}):')
    for name in without_media:
        print(f'  {name}')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dataset', type=Path, help='Path to a free-exercise-db clone')
    parser.add_argument('--threshold', type=float, default=0.75)
    args = parser.parse_args()
    if not 0 <= args.threshold <= 1:
        parser.error('--threshold must be between 0 and 1')
    project_root = Path(__file__).resolve().parents[1]
    dataset_root = args.dataset.resolve()
    build_media(project_root, dataset_root, args.threshold)


if __name__ == '__main__':
    main()
