import re
import json
from pathlib import Path
from datetime import datetime
from contextlib import suppress

from dateutil.parser import ParserError
from dateutil.parser import parse as parse_date

from jerma_subtitles.srt import clean_title, parse_subtitle_filename

DATE_PATTERN = re.compile(r'str?eamed\/recorded on (.*?)\)|Streamed (.*?)$')
SEPARATOR_PATTERN = re.compile(r'[- _]+')
STREAM_TITLE_PATTERN = re.compile(r'stream was "(.*?)"')
YEAR_ESTIMATE_PATTERN = re.compile(r'\d{4}(?:[\s-]+\d{4})?')
THUMBNAIL_SQP_PATTERN = re.compile(r'\?sqp=.*')
REQUIRED_INFO = ('id', 'title', 'duration', 'thumbnail', 'upload_date')


def format_duration(seconds: float) -> str:
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f'{hours}:{minutes:02}:{seconds:02}'
    return f'{minutes}:{seconds:02}' if minutes else str(seconds)


def parse_duration(duration: str) -> int:
    seconds = 0
    for part in duration.split(':'):
        seconds = seconds * 60 + int(part)
    return seconds


def _stream_title(description: str) -> str | None:
    match = STREAM_TITLE_PATTERN.search(description)
    return match.group(1) if match and match.group(1) != '???' else None


def _stream_date(description: str) -> str | None:
    stream_date = None
    if match := DATE_PATTERN.search(description):
        text = (match.group(1) or match.group(2) or '').replace('Novmeber', 'November')
        if text:
            with suppress(ParserError):
                stream_date = parse_date(text, yearfirst=False, dayfirst=False, fuzzy=True).strftime('%Y-%m-%d')

    if not stream_date and (match := YEAR_ESTIMATE_PATTERN.search(description)):
        stream_date = SEPARATOR_PATTERN.sub('-', match.group())

    if stream_date and not 2010 <= int(stream_date[:4]) <= datetime.now().year:
        return None
    return stream_date


def build_entry(info: dict) -> dict:
    if missing := [key for key in REQUIRED_INFO if not info.get(key)]:
        raise ValueError(f'Missing info: {", ".join(missing)}')
    description = info.get('description') or ''

    return {
        'id': info['id'],
        'title': clean_title(info['title']),
        'duration': format_duration(info['duration']),
        'thumbnail': THUMBNAIL_SQP_PATTERN.sub('', info['thumbnail']),
        'upload_date': parse_date(info['upload_date'], yearfirst=True).strftime('%Y-%m-%d'),
        'stream_title': _stream_title(description),
        'stream_date': _stream_date(description),
    }


def load_videos(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else []


def save_videos(path: Path, entries: list[dict]):
    entries = sorted(entries, key=lambda entry: (entry['upload_date'], entry['title']))
    temp_path = path.with_suffix('.part')
    temp_path.write_text(json.dumps(entries, indent='\t', ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    temp_path.replace(path)


def add_entry(path: Path, entry: dict):
    save_videos(path, [other for other in load_videos(path) if other['id'] != entry['id']] + [entry])


def missing_ids(path: Path, subtitles_dir: Path) -> list[str]:
    known_ids = {entry['id'] for entry in load_videos(path)}
    parsed_filenames = map(parse_subtitle_filename, sorted(file.name for file in subtitles_dir.glob('*.srt')))
    return [parsed[1] for parsed in parsed_filenames if parsed and parsed[1] not in known_ids]
