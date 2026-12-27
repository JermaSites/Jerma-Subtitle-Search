import re
import subprocess
import webbrowser
from pathlib import Path
from dataclasses import dataclass

from jerma_subtitles.srt import Cue, read_srt, format_timestamp, parse_subtitle_filename
from jerma_subtitles.paths import read_lines, append_line
from jerma_subtitles.videos_json import load_videos, parse_duration

MAX_LINE_LENGTH = 500
LINE_REPEAT_THRESHOLD = 10  # lowering this exponentially increases the number of detections
LONG_REPETITION_PATTERN = re.compile(r'(.)\1{14,}')
NON_ASCII_PATTERN = re.compile(r'[^\x00-\x7F]')
SUSPICIOUS_PHRASES = ('italics',)
AUDIO_EXTENSIONS = ('.mp3', '.mp4', '.m4a', '.mkv', '.opus', '.webm')


@dataclass
class Hallucination:
    second: float
    filename: str
    line_number: int
    url: str | None
    reason: str

    def __str__(self) -> str:
        return f'{self.reason}: {self.filename} at second {self.second}'


def detect_hallucinations(subtitles_dir: Path, videos_json: Path, ignored_log: Path) -> list[Hallucination]:
    ignored = set(read_lines(ignored_log))
    videos = {entry['id']: entry for entry in load_videos(videos_json)}
    hallucinations = []

    for path in sorted(subtitles_dir.glob('*.srt')):
        parsed_filename = parse_subtitle_filename(path.name)
        if not parsed_filename:
            continue

        video = videos.get(parsed_filename[1])
        if not video:
            print(f'Info not found for: {path.name}')
        duration = parse_duration(video['duration']) if video else 0
        url = f'https://youtube.com/watch?v={video["id"]}' if video else None

        repeat_count = 1
        first_repeat = None
        previous_text = None

        for cue in read_srt(path):
            if cue.text == previous_text:
                repeat_count += 1
            else:
                repeat_count = 1
                first_repeat = cue
            previous_text = cue.text
            checks = (
                ('Line repeated', repeat_count == LINE_REPEAT_THRESHOLD, first_repeat),
                ('Line exceeds max char count', len(cue.text) > MAX_LINE_LENGTH, cue),
                ('Long repetition of the same character', LONG_REPETITION_PATTERN.search(cue.text), cue),
                ('Non-ASCII character', NON_ASCII_PATTERN.search(cue.text), cue),
                ('Timestamp longer than video duration', cue.start > duration, cue),
                (
                    'Phrase prone to hallucinations',
                    any(phrase in cue.text.lower() for phrase in SUSPICIOUS_PHRASES),
                    cue,
                ),
            )
            for reason, detected, target in checks:
                if detected:
                    hallucination = Hallucination(cue.start, path.name, find_line(path, target), url, reason)
                    if str(hallucination) not in ignored:
                        hallucinations.append(hallucination)

    return hallucinations


def find_line(path: Path, cue: Cue) -> int:
    timestamp = format_timestamp(cue.start)
    lines = path.read_text(encoding='utf-8').splitlines()
    return next((number for number, line in enumerate(lines, 2) if line.startswith(timestamp)), 1)


def find_audio(filename: str, audio_dir: Path) -> Path | None:
    video_id = parse_subtitle_filename(filename)[1]
    candidates = (audio_dir / f'{video_id}{extension}' for extension in AUDIO_EXTENSIONS)
    return next((path for path in candidates if path.exists()), None)


def review_hallucinations(
    subtitles_dir: Path, videos_json: Path, ignored_log: Path, audio_dir: Path, media_player: str
):
    print('Processing files...')
    hallucinations = detect_hallucinations(subtitles_dir, videos_json, ignored_log)
    print(f'Detected {len(hallucinations)} hallucinations')

    for hallucination in hallucinations:
        print(
            f'\n{"=" * 40}\n'
            f'Reason      : {hallucination.reason}\n'
            f'File        : {hallucination.filename}\n'
            f'Line Number : {hallucination.line_number}\n'
            f'Timestamp   : {hallucination.second} seconds\n'
            f'{"=" * 40}\n'
        )
        subprocess.run(['code', '-g', f'{subtitles_dir / hallucination.filename}:{hallucination.line_number}'])

        player = None
        open_second = max(0, hallucination.second - 10)
        if audio_path := find_audio(hallucination.filename, audio_dir):
            print(f'Opening audio file: {audio_path}')
            player = subprocess.Popen([media_player, audio_path.resolve().as_uri(), f'--start-time={open_second}'])
        elif hallucination.url:
            webbrowser.open(f'{hallucination.url}&t={int(open_second)}s')

        if input('Ignore this hallucination? (y/n) ').strip().lower() == 'y':
            append_line(ignored_log, str(hallucination))
        if player:
            player.kill()
