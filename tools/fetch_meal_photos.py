#!/usr/bin/env python
"""Build a Pexels photo review checklist and apply only explicitly approved images."""

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen


FIELDS = (
    'meal_name',
    'status',
    'current_image',
    'candidate_image_url',
    'source_url',
    'photographer',
    'alt',
    'approved',
    'review_notes',
)
MAX_IMAGE_BYTES = 15 * 1024 * 1024
IMAGE_EXTENSIONS = {
    'image/jpeg': '.jpg',
    'image/png': '.png',
    'image/webp': '.webp',
}
IMAGE_SIGNATURES = {
    'image/jpeg': lambda content: content.startswith(b'\xff\xd8\xff'),
    'image/png': lambda content: content.startswith(b'\x89PNG\r\n\x1a\n'),
    'image/webp': lambda content: len(content) >= 12 and content[:4] == b'RIFF' and content[8:12] == b'WEBP',
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_meal_titles(root: Path) -> list[str]:
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fittrack.settings')
    sys.path.insert(0, str(root))
    import django

    django.setup()

    from tracker.models import MealOption

    return sorted(set(MealOption.objects.values_list('title', flat=True)))


def load_media_map(root: Path) -> dict:
    path = root / 'static' / 'data' / 'meal_media.json'
    if not path.is_file():
        return {'license': {'name': 'Pexels License', 'url': 'https://www.pexels.com/license/'}, 'meals': {}}
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data.get('meals'), dict):
        raise ValueError(f'Expected a meals object in {path}.')
    return data


def image_exists(root: Path, image_url: str) -> bool:
    if not image_url.startswith('/static/'):
        return False
    return (root / image_url.lstrip('/')).is_file()


def base_rows(root: Path, titles: list[str], meals: dict) -> list[dict[str, str]]:
    rows = []
    for title in titles:
        entry = meals.get(title, {})
        current_image = entry.get('image', '')
        exists = bool(current_image and image_exists(root, current_image))
        rows.append({
            'meal_name': title,
            'status': 'existing-matched' if exists else 'needs-review',
            'current_image': current_image,
            'candidate_image_url': '',
            'source_url': entry.get('source', ''),
            'photographer': entry.get('photographer', ''),
            'alt': entry.get('alt', ''),
            'approved': '',
            'review_notes': '' if exists else 'No matching local photo; keep the neutral utensils tile until reviewed.',
        })
    return rows


def search_pexels(title: str, api_key: str) -> list[dict[str, str]]:
    url = (
        'https://api.pexels.com/v1/search?query='
        + quote(title)
        + '&per_page=3&orientation=landscape'
    )
    request = Request(url, headers={'Authorization': api_key, 'User-Agent': 'FitTrack meal photo review'})
    try:
        with urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode('utf-8'))
    except HTTPError as error:
        raise RuntimeError(f'Pexels search failed with HTTP {error.code} for "{title}".') from error
    except URLError as error:
        raise RuntimeError(f'Pexels search could not reach the service for "{title}": {error.reason}') from error

    candidates = []
    for photo in payload.get('photos', []):
        source = photo.get('src', {})
        image_url = source.get('medium') or source.get('large') or source.get('original', '')
        page_url = photo.get('url', '')
        photographer = photo.get('photographer', '')
        if image_url and page_url:
            candidates.append({
                'candidate_image_url': image_url,
                'source_url': page_url,
                'photographer': photographer,
                'alt': photo.get('alt') or f'Photo of {title}',
            })
    return candidates


def write_review(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def create_checklist(root: Path, review_path: Path, search: bool) -> None:
    data = load_media_map(root)
    rows = base_rows(root, load_meal_titles(root), data['meals'])
    if search:
        api_key = os.getenv('PEXELS_API_KEY', '').strip()
        if not api_key:
            raise RuntimeError(
                'PEXELS_API_KEY is not set. Set it in your shell before using --search; '
                'the local checklist can still be generated without a key.'
            )
        candidates_rows = []
        for row in rows:
            if row['status'] == 'existing-matched':
                candidates_rows.append(row)
                continue
            candidates = search_pexels(row['meal_name'], api_key)
            if not candidates:
                row['review_notes'] = 'Pexels returned no candidates; keep the neutral placeholder.'
                candidates_rows.append(row)
                continue
            for candidate in candidates:
                candidates_rows.append({
                    **row,
                    **candidate,
                    'status': 'candidate-review',
                    'approved': '',
                    'review_notes': 'Review dish relevance and Pexels source page; approve one row at most.',
                })
        rows = candidates_rows

    write_review(review_path, rows)
    matched = sum(row['status'] == 'existing-matched' for row in rows)
    needs_review = sum(row['status'] != 'existing-matched' for row in rows)
    print(f'Wrote {review_path}')
    print(f'Existing exact-title photos: {matched}; rows needing review: {needs_review}.')


def validate_pexels_urls(image_url: str, source_url: str, meal_name: str) -> None:
    image = urlparse(image_url)
    source = urlparse(source_url)
    if image.scheme != 'https' or image.hostname != 'images.pexels.com':
        raise ValueError(f'Candidate image URL for "{meal_name}" is not a Pexels HTTPS image.')
    if source.scheme != 'https' or source.hostname != 'www.pexels.com' or not source.path.startswith('/photo/'):
        raise ValueError(f'Source page for "{meal_name}" is not a Pexels photo page.')


def download_candidate(image_url: str, meal_name: str) -> tuple[bytes, str]:
    request = Request(image_url, headers={'User-Agent': 'FitTrack approved meal photo'})
    try:
        with urlopen(request, timeout=30) as response:
            content_type = response.headers.get_content_type().lower()
            extension = IMAGE_EXTENSIONS.get(content_type)
            if not extension:
                raise ValueError(f'Unsupported image type "{content_type}" for "{meal_name}".')
            content = response.read(MAX_IMAGE_BYTES + 1)
    except HTTPError as error:
        raise RuntimeError(f'Image download failed with HTTP {error.code} for "{meal_name}".') from error
    except URLError as error:
        raise RuntimeError(f'Image download could not reach the service for "{meal_name}": {error.reason}') from error

    if len(content) > MAX_IMAGE_BYTES:
        raise ValueError(f'Image for "{meal_name}" exceeds the 15 MB download limit.')
    if not content:
        raise ValueError(f'Image download for "{meal_name}" was empty.')
    if not IMAGE_SIGNATURES[content_type](content):
        raise ValueError(f'Downloaded content for "{meal_name}" is not a valid {content_type} image.')
    return content, extension


def slugify(value: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', value.casefold()).strip('-')


def apply_approved(root: Path, review_path: Path) -> None:
    with review_path.open('r', encoding='utf-8-sig', newline='') as review:
        rows = list(csv.DictReader(review))
    approved = [
        row for row in rows
        if row.get('approved', '').strip().casefold() in {'yes', 'true', '1'}
    ]
    if not approved:
        raise RuntimeError(f'No rows are approved in {review_path}; no photos were changed.')

    names = [row.get('meal_name', '').strip() for row in approved]
    if any(not name for name in names) or len(set(names)) != len(names):
        raise ValueError('Approve at most one candidate per meal and keep each meal name non-empty.')

    staged = []
    for row in approved:
        meal_name = row['meal_name'].strip()
        image_url = row.get('candidate_image_url', '').strip()
        source_url = row.get('source_url', '').strip()
        validate_pexels_urls(image_url, source_url, meal_name)
        content, extension = download_candidate(image_url, meal_name)
        filename = f'{slugify(meal_name)}{extension}'
        staged.append((row, filename, content))

    data = load_media_map(root)
    meals = data['meals']
    media_dir = root / 'static' / 'img' / 'meals'
    media_dir.mkdir(parents=True, exist_ok=True)
    for row, filename, content in staged:
        (media_dir / filename).write_bytes(content)
        meals[row['meal_name'].strip()] = {
            'image': f'/static/img/meals/{filename}',
            'alt': row.get('alt', '').strip() or f'Photo of {row["meal_name"].strip()}',
            'source': row['source_url'].strip(),
            'photographer': row.get('photographer', '').strip(),
            'license': 'Pexels License',
        }

    data['license'] = {'name': 'Pexels License', 'url': 'https://www.pexels.com/license/'}
    map_path = root / 'static' / 'data' / 'meal_media.json'
    map_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'Applied {len(staged)} approved Pexels photo(s) and updated {map_path}.')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--search', action='store_true', help='Search Pexels for missing titles.')
    mode.add_argument('--apply', action='store_true', help='Download only rows marked approved=yes.')
    parser.add_argument(
        '--review-file',
        type=Path,
        default=project_root() / 'static' / 'data' / 'meal_photo_review.csv',
        help='Human-editable CSV checklist and candidate review file.',
    )
    args = parser.parse_args()
    root = project_root()
    review_path = args.review_file.resolve()
    try:
        if args.apply:
            apply_approved(root, review_path)
        else:
            create_checklist(root, review_path, args.search)
    except (RuntimeError, ValueError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
