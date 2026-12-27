import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace, dataclass

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

from jerma_subtitles.srt import Cue, read_srt

JS_RUNTIMES = ('deno', 'bun', 'node')
UNAVAILABLE_PATTERN = re.compile(r'Video unavailable|This video has been removed|This video is private')
# YouTube also says "unavailable" when it's blocking the IP address
BLOCKED_PATTERN = re.compile(r'try again later|rate-limited|not a bot')
UNLISTED_TITLES = ('[Private video]', '[Deleted video]')


class UnavailableError(Exception):
    """The video doesn't exist anymore."""


@dataclass(frozen=True)
class Video:
    id: str
    url: str
    title: str
    duration: int
    extractor: str

    @property
    def archive_id(self) -> str:
        return f'{self.extractor} {self.id}'

    @property
    def is_youtube(self) -> bool:
        return self.extractor == 'youtube'


class _Logger:
    def __init__(self):
        self.problems: list[str] = []

    def debug(self, message: str):
        if not message.startswith('[debug] '):
            print(message, flush=True)

    def warning(self, message: str):
        self.problems.append(message)
        print(f'WARNING: {message}', flush=True)

    def error(self, message: str):
        self.problems.append(message)
        print(message, flush=True)


def _options(cookies: Path | None, **options) -> dict:
    return {
        'cookiefile': str(cookies) if cookies else None,
        'js_runtimes': {name: {} for name in JS_RUNTIMES if shutil.which(name)},
        'noprogress': True,
        'quiet': True,
        **options,
    }


def list_videos(urls: list[str], cookies: Path | None = None) -> list[Video]:
    videos: dict[str, Video] = {}

    def add(entry: dict | None):
        if not entry:
            return
        if 'entries' in entry:
            for child in entry['entries']:
                add(child)
            return
        extractor = (entry.get('ie_key') or entry.get('extractor_key') or 'generic').lower()
        if extractor == 'youtubetab':
            add(ydl.extract_info(entry['url'], download=False))
            return
        if entry.get('title') in UNLISTED_TITLES:
            return
        url = entry.get('webpage_url') or entry['url']
        video = Video(entry['id'], url, entry.get('title') or entry['id'], int(entry.get('duration') or 0), extractor)
        videos.setdefault(video.archive_id, video)

    with YoutubeDL(_options(cookies, extract_flat='in_playlist', ignore_no_formats_error=True)) as ydl:
        for url in urls:
            add(ydl.extract_info(url, download=False))
    return list(videos.values())


def add_missing_durations(videos: list[Video], playlists: list[str], cookies: Path | None = None) -> list[Video]:
    # when YouTube blocks an IP address, playlists still have durations but the videos' own pages don't
    if all(video.duration or not video.is_youtube for video in videos):
        return videos
    durations = {video.archive_id: video.duration for video in list_videos(playlists, cookies)}
    return [replace(video, duration=video.duration or durations.get(video.archive_id, 0)) for video in videos]


def get_info(video: Video, cookies: Path | None = None) -> dict:
    # when YouTube blocks an IP address, the video's page still has everything except the duration
    logger = _Logger()
    try:
        with YoutubeDL(_options(cookies, ignore_no_formats_error=True, logger=logger)) as ydl:
            info = ydl.extract_info(video.url, download=False)
    except DownloadError as e:
        logger.problems.append(str(e))
        info = None

    problems = '\n'.join(logger.problems)
    if UNAVAILABLE_PATTERN.search(problems) and not BLOCKED_PATTERN.search(problems):
        raise UnavailableError(video.url)
    if not info:
        raise RuntimeError(f'No info available for {video.url}')

    info['duration'] = info.get('duration') or video.duration
    return info


def download_audio(video: Video, audio_dir: Path, cookies: Path | None = None) -> Path:
    audio_dir.mkdir(parents=True, exist_ok=True)
    options = _options(cookies, format='bestaudio/best', outtmpl=str(audio_dir / '%(id)s.%(ext)s'))
    with YoutubeDL(options) as ydl:
        info = ydl.extract_info(video.url)
        return Path(info['requested_downloads'][0]['filepath'])


def download_captions(video: Video, cookies: Path | None = None) -> list[Cue] | None:
    with TemporaryDirectory() as temp_dir:
        options = _options(
            cookies,
            ignore_no_formats_error=True,
            outtmpl=str(Path(temp_dir) / '%(id)s.%(ext)s'),
            postprocessors=[{'key': 'FFmpegSubtitlesConvertor', 'format': 'srt', 'when': 'before_dl'}],
            skip_download=True,
            subtitleslangs=['en.*'],
            writeautomaticsub=True,
            writesubtitles=True,
        )
        with YoutubeDL(options) as ydl:
            manual = ydl.extract_info(video.url).get('subtitles') or {}

        paths = {path.suffixes[-2].removeprefix('.'): path for path in Path(temp_dir).glob('*.srt')}
        if not paths:
            return None
        language = min(paths, key=lambda language: (language not in manual, language != 'en', language))
        return read_srt(paths[language])
