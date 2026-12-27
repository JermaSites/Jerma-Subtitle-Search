from typing import Protocol
from pathlib import Path

from jerma_subtitles.srt import Cue


class TranscriptionError(Exception):
    """A video couldn't be transcribed, others might still work."""


class SourceDownloadError(TranscriptionError):
    """The model couldn't get the video from YouTube."""


class FatalTranscriptionError(Exception):
    """Nothing can be transcribed, e.g. because of a wrong token or missing credits."""


class Transcriber(Protocol):
    accepts_youtube_urls: bool
    price_per_minute: float

    def transcribe_url(self, url: str, duration: float, keyterms: list[str]) -> list[Cue]: ...

    def transcribe_file(self, path: Path, keyterms: list[str]) -> list[Cue]: ...
