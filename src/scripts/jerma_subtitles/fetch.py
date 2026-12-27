import os
from pathlib import Path
from collections import Counter
from dataclasses import dataclass

from jerma_subtitles.srt import Cue, write_srt, clean_title, subtitle_filename
from jerma_subtitles.paths import REFINED_LOG, KEYTERMS_FILE, DOWNLOADED_LOG, UNAVAILABLE_LOG, read_lines, append_line
from jerma_subtitles.youtube import Video, UnavailableError, get_info, download_audio, download_captions
from jerma_subtitles.videos_json import add_entry, build_entry, format_duration
from jerma_subtitles.replacements import refine_cues, print_counts, write_refined_log
from jerma_subtitles.transcribers import Transcriber, TranscriptionError, FatalTranscriptionError

UNFINISHED_LIVE_STATUSES = ('is_live', 'is_upcoming', 'post_live')


@dataclass
class Fetcher:
    transcriber: Transcriber | None
    subtitles_dir: Path
    videos_json: Path
    audio_dir: Path
    cookies: Path | None = None
    prefer_existing: bool = False
    keep_audio: bool = False
    force_download: bool = False

    def __post_init__(self):
        self.replacement_counts = Counter()
        self.common_keyterms = read_lines(KEYTERMS_FILE)

    def fetch(self, video: Video) -> bool:
        info = get_info(video, self.cookies)
        if info.get('live_status') in UNFINISHED_LIVE_STATUSES:
            print('Not finished streaming or processing yet, skipping')
            return False
        entry = build_entry(info)  # before transcribing, so missing info doesn't waste money

        cues = self._get_cues(video)
        if cues is None:
            print('No captions available, skipping')
            return False
        if not cues:
            print(f'::warning::No speech found in {video.url}')

        cues = refine_cues(cues, self.replacement_counts)
        if cues:
            write_srt(self.subtitles_dir / subtitle_filename(entry['title'], video.id), cues)
            add_entry(self.videos_json, entry)
            write_refined_log({*read_lines(REFINED_LOG), video.id})
        append_line(DOWNLOADED_LOG, video.archive_id)
        return True

    def _get_cues(self, video: Video) -> list[Cue] | None:
        if self.prefer_existing and (cues := download_captions(video, self.cookies)):
            return cues
        if not self.transcriber:
            return None

        keyterms = self._keyterms(video)
        if self.transcriber.accepts_youtube_urls and video.is_youtube and not self.force_download:
            try:
                return self.transcriber.transcribe_url(video.url, video.duration, keyterms)
            except TranscriptionError as e:
                print(f'Transcribing by URL failed, downloading the audio instead: {e}')

        audio_path = download_audio(video, self.audio_dir, self.cookies)
        cues = self.transcriber.transcribe_file(audio_path, keyterms)
        if not self.keep_audio:
            audio_path.unlink()
        return cues

    def _keyterms(self, video: Video) -> list[str]:
        title = clean_title(video.title).split(' (')[0].split(' [')[0].strip()
        is_valid = title and len(title) <= 50 and len(title.split()) <= 5 and not set(title) & set('<>{}[]\\')
        return list(dict.fromkeys([title, *self.common_keyterms] if is_valid else self.common_keyterms))


def select_new(videos: list[Video], limit: int | None) -> list[Video]:
    done = set(read_lines(DOWNLOADED_LOG))
    return [video for video in videos if video.archive_id not in done][:limit]


def print_plan(videos: list[Video], price_per_minute: float):
    for video in videos:
        print(f'{video.id}  {format_duration(video.duration):>8}  {video.title}')
    minutes = sum(video.duration for video in videos) / 60
    print(f'{len(videos)} videos, {minutes / 60:.1f} hours, about ${minutes * price_per_minute:.2f}', flush=True)


def fetch_all(fetcher: Fetcher, videos: list[Video]) -> bool:
    failures = []
    finished = 0
    for index, video in enumerate(videos, 1):
        print(f'\n[{index}/{len(videos)}] {video.title} ({video.url})', flush=True)
        try:
            finished += fetcher.fetch(video)
        except UnavailableError:
            print('Video is unavailable, not trying it again')
            append_line(UNAVAILABLE_LOG, video.url)
            append_line(DOWNLOADED_LOG, video.archive_id)
        except FatalTranscriptionError as e:
            failures.append(f'{video.url}: {e}')
            break
        except Exception as e:
            failures.append(f'{video.url}: {type(e).__name__}: {e}')
            print(failures[-1])

    print()
    print_counts(fetcher.replacement_counts)
    print(f'\n{finished} videos added, {len(failures)} failed')
    prefix = '::error::' if os.environ.get('GITHUB_ACTIONS') else ''
    for failure in failures:
        print(prefix + ' '.join(failure.split()))
    return bool(finished) or not failures
