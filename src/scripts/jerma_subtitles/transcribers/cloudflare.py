import os
import json
import time
import base64
from pathlib import Path
from dataclasses import dataclass
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import requests
from urllib3 import Retry
from requests.adapters import HTTPAdapter

from jerma_subtitles.srt import Cue
from jerma_subtitles.transcribers import TranscriptionError, SourceDownloadError, FatalTranscriptionError
from jerma_subtitles.transcribers.cues import Word, merge_chunks, words_to_cues
from jerma_subtitles.transcribers.audio import OVERLAP, chunk_ranges, get_duration, extract_chunk

MAX_KEYTERMS = 100
PARALLEL_REQUESTS = 4
CHUNK_TIMEOUT = 15 * 60
URL_TIMEOUT = 60 * 60
URL_TRIES = 6
URL_RETRY_DELAY = 20
MAX_URL_DURATION = 4 * 60 * 60  # longer videos time out, but might still get billed


@dataclass(frozen=True)
class Model:
    id: str
    price_per_minute: float
    keyterms_price_per_minute: float
    chunk_length: int
    build_input: Callable[[str, list[str]], dict]
    parse_words: Callable[[dict], list[Word]]
    accepts_youtube_urls: bool = False


def _data_uri(audio: str) -> str:
    return f'data:audio/ogg;base64,{audio}'


def _scribe_input(keyterms: list[str]) -> dict:
    model_input = {'language_code': 'en', 'tag_audio_events': False, 'timestamps_granularity': 'word'}
    return {**model_input, 'keyterms': keyterms} if keyterms else model_input


def _universal_input(audio: str, keyterms: list[str]) -> dict:
    model_input = {'audio_url': _data_uri(audio), 'language_code': 'en'}
    return {**model_input, 'keyterms_prompt': keyterms} if keyterms else model_input


def _whisper_input(audio: str, _: list[str]) -> dict:
    return {'audio': audio, 'language': 'en', 'vad_filter': True, 'condition_on_previous_text': False}


def _scribe_words(result: dict) -> list[Word]:
    return [Word(word['text'], word['start'], word['end']) for word in result['words'] if word['type'] == 'word']


def _universal_words(result: dict) -> list[Word]:
    return [Word(word['text'], word['start'] / 1000, word['end'] / 1000) for word in result['words'] or []]


def _whisper_words(result: dict) -> list[Word]:
    return [
        Word(word['word'].strip(), word['start'], word['end'])
        for segment in result['segments']
        for word in segment['words']
    ]


MODELS = {
    'scribe-v3': Model(
        id='elevenlabs/scribe-v3',
        price_per_minute=0.003333,
        keyterms_price_per_minute=0.000833,
        chunk_length=30 * 60,
        build_input=lambda audio, keyterms: {'file': _data_uri(audio), **_scribe_input(keyterms)},
        parse_words=_scribe_words,
        accepts_youtube_urls=True,
    ),
    'universal-3.5-pro': Model(
        id='assemblyai/universal-3.5-pro',
        price_per_minute=0.0035,
        keyterms_price_per_minute=0.00083,
        chunk_length=30 * 60,
        build_input=_universal_input,
        parse_words=_universal_words,
    ),
    'whisper-large-v3-turbo': Model(
        id='@cf/openai/whisper-large-v3-turbo',
        price_per_minute=0.000513,
        keyterms_price_per_minute=0,
        chunk_length=10 * 60,
        build_input=_whisper_input,
        parse_words=_whisper_words,
    ),
}
DEFAULT_MODEL = 'scribe-v3'


def _unwrap(response: dict) -> dict:
    while isinstance(response.get('result'), dict):
        response = response['result']
    return response


def _create_session(retry_timeouts: bool) -> requests.Session:
    statuses = [429, 500, 502, 503]
    if retry_timeouts:
        statuses += [504, 524]
    retry = Retry(
        total=4,
        read=4 if retry_timeouts else 0,
        backoff_factor=5,
        status_forcelist=statuses,
        allowed_methods=None,
        raise_on_status=False,
    )
    session = requests.Session()
    session.mount('https://', HTTPAdapter(max_retries=retry))
    return session


class CloudflareTranscriber:
    def __init__(self, model: str = DEFAULT_MODEL, use_keyterms: bool = True):
        self.model = MODELS[model]
        self.use_keyterms = use_keyterms and self.model.keyterms_price_per_minute > 0
        self.accepts_youtube_urls = self.model.accepts_youtube_urls
        self.price_per_minute = self.model.price_per_minute
        if self.use_keyterms:
            self.price_per_minute += self.model.keyterms_price_per_minute
        try:
            account_id = os.environ['CLOUDFLARE_ACCOUNT_ID']
            self.token = os.environ['CLOUDFLARE_API_TOKEN']
        except KeyError as e:
            raise FatalTranscriptionError(f'{e.args[0]} is not set') from None
        self.url = f'https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run'
        self.gateway = os.environ.get('CLOUDFLARE_GATEWAY_ID') or 'default'

    def transcribe_url(self, url: str, duration: float, keyterms: list[str]) -> list[Cue]:
        if duration > MAX_URL_DURATION:
            raise TranscriptionError(f'Longer than {MAX_URL_DURATION // 3600} hours')
        model_input = {'source_url': url, **_scribe_input(self._limit_keyterms(keyterms))}
        result = self._run_url(model_input)
        transcribed = result.get('audio_duration_secs') or duration
        if transcribed < duration * 0.95:
            raise TranscriptionError(f'Only {transcribed:.0f} of {duration:.0f} seconds were transcribed')
        return words_to_cues(self._parse(result))

    def _run_url(self, model_input: dict) -> dict:
        # ElevenLabs' YouTube downloads fail randomly, the same video often works a moment later
        for attempt in range(1, URL_TRIES + 1):
            try:
                # a timed out transcription is probably billed anyway
                return self._run(model_input, URL_TIMEOUT, retry_timeouts=False)
            except SourceDownloadError:
                if attempt == URL_TRIES:
                    raise
                print(f"Scribe couldn't get the video, retrying ({attempt}/{URL_TRIES - 1})", flush=True)
                time.sleep(URL_RETRY_DELAY)

    def transcribe_file(self, path: Path, keyterms: list[str]) -> list[Cue]:
        keyterms = self._limit_keyterms(keyterms)
        ranges = chunk_ranges(get_duration(path), self.model.chunk_length)

        def transcribe(chunk: tuple[float, float]) -> tuple[float, list[Word]]:
            audio = base64.b64encode(extract_chunk(path, *chunk)).decode()
            words = self._parse(self._run(self.model.build_input(audio, keyterms), CHUNK_TIMEOUT))
            print(f'  transcribed {chunk[0] / 60:.0f}-{sum(chunk) / 60:.0f} min', flush=True)
            return chunk[0], words

        pool = ThreadPoolExecutor(PARALLEL_REQUESTS)
        try:
            chunks = list(pool.map(transcribe, ranges))
        finally:
            pool.shutdown(cancel_futures=True)  # don't pay for the rest if one failed
        return words_to_cues(merge_chunks(chunks, OVERLAP))

    def _limit_keyterms(self, keyterms: list[str]) -> list[str]:
        return keyterms[:MAX_KEYTERMS] if self.use_keyterms else []

    def _parse(self, result: dict) -> list[Word]:
        try:
            return self.model.parse_words(result)
        except (KeyError, TypeError) as e:
            raise TranscriptionError(f'Unexpected response ({e!r}): {json.dumps(result)[:500]}') from e

    def _run(self, model_input: dict, timeout: float, retry_timeouts: bool = True) -> dict:
        session = _create_session(retry_timeouts)
        body = {'model': self.model.id, 'input': model_input}
        headers = {'Authorization': f'Bearer {self.token}', 'cf-aig-gateway-id': self.gateway}
        try:
            with session.post(self.url, json=body, headers=headers, timeout=timeout) as response:
                if response.status_code in (401, 402, 403):
                    raise FatalTranscriptionError(f'HTTP {response.status_code}: {response.text[:500]}')
                if 'Failed to download the file' in response.text and not response.ok:
                    raise SourceDownloadError(f'HTTP {response.status_code}: {response.text[:500]}')
                if not response.ok:
                    raise TranscriptionError(f'HTTP {response.status_code}: {response.text[:500]}')
                return _unwrap(response.json())
        except requests.RequestException as e:
            raise TranscriptionError(f'{type(e).__name__}: {e}') from e
