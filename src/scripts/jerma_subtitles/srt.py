import re
from pathlib import Path
from datetime import timedelta
from dataclasses import dataclass

import srt

SUBTITLE_SUFFIX = '.en.srt'
BIG_SOLIDUS = '⧸'  # stands in for '/', which can't appear in filenames

_filename_pattern = re.compile(r'^(?P<title>.*) \[(?P<id>[^\[\]]+)\]\.en\.srt$')
_title_trim_pattern = re.compile(
    r'Jerma985\s*Full\s*Stream:\s*|Jerma\s*Streams?\s*-\s*|Jerma985\s*\|\s*|\s*[([]?reuploade?d?[)]]?', re.IGNORECASE
)


@dataclass
class Cue:
    start: float
    end: float
    text: str


def clean_title(title: str) -> str:
    return _title_trim_pattern.sub('', title).strip()


def subtitle_filename(title: str, video_id: str) -> str:
    return f'{title.replace("/", BIG_SOLIDUS)} [{video_id}]{SUBTITLE_SUFFIX}'


def parse_subtitle_filename(filename: str) -> tuple[str, str] | None:
    match = _filename_pattern.match(Path(filename).name)
    if not match:
        return None
    return match.group('title').replace(BIG_SOLIDUS, '/'), match.group('id')


def _to_timedelta(seconds: float) -> timedelta:
    return timedelta(milliseconds=max(0, round(seconds * 1000)))


def format_timestamp(seconds: float) -> str:
    return srt.timedelta_to_srt_timestamp(_to_timedelta(seconds))


def parse_srt(content: str) -> list[Cue]:
    return [Cue(cue.start.total_seconds(), cue.end.total_seconds(), cue.content.strip()) for cue in srt.parse(content)]


def serialize_srt(cues: list[Cue]) -> str:
    subtitles = [
        srt.Subtitle(index, _to_timedelta(cue.start), _to_timedelta(cue.end), cue.text)
        for index, cue in enumerate(cues, 1)
    ]
    # reindexing would drop cues without a duration
    return srt.compose(subtitles, reindex=False).removesuffix('\n')


def read_srt(path: str | Path) -> list[Cue]:
    return parse_srt(Path(path).read_text(encoding='utf-8'))


def write_srt(path: str | Path, cues: list[Cue]):
    temp_path = Path(f'{path}.part')
    temp_path.write_text(serialize_srt(cues), encoding='utf-8', newline='\n')
    temp_path.replace(path)
