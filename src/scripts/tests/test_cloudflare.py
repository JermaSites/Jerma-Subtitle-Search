import json
from itertools import pairwise

import pytest
import requests
import responses

from jerma_subtitles.transcribers import TranscriptionError, FatalTranscriptionError, cloudflare
from jerma_subtitles.transcribers.audio import OVERLAP, chunk_ranges

URL = 'https://api.cloudflare.com/client/v4/accounts/account/ai/run'
SCRIBE_RESULT = {
    'state': 'Completed',
    'result': {
        'text': "Okay, I'm here.",
        'words': [
            {'text': 'Okay,', 'type': 'word', 'start': 2.42, 'end': 2.52},
            {'text': ' ', 'type': 'spacing', 'start': 2.52, 'end': 2.6},
            {'text': "I'm", 'type': 'word', 'start': 2.6, 'end': 2.7},
            {'text': ' ', 'type': 'spacing', 'start': 2.7, 'end': 2.74},
            {'text': 'here.', 'type': 'word', 'start': 2.74, 'end': 2.9},
        ],
    },
}
UNIVERSAL_RESULT = {'status': 'completed', 'words': [{'text': 'The', 'start': 32, 'end': 129}]}
WHISPER_RESULT = {
    'result': {'segments': [{'words': [{'word': ' Picked', 'start': 11.36, 'end': 11.76}]}]},
    'success': True,
}


@pytest.fixture
def respond(monkeypatch):
    monkeypatch.setenv('CLOUDFLARE_ACCOUNT_ID', 'account')
    monkeypatch.setenv('CLOUDFLARE_API_TOKEN', 'token')
    monkeypatch.setattr('urllib3.Retry.sleep', lambda *_: None)

    with responses.RequestsMock() as mock:

        def add_responses(*results):
            for result in results:
                if isinstance(result, str):
                    mock.post(URL, status=400, json={'errors': [{'message': result}]})
                elif isinstance(result, int):
                    mock.post(URL, status=result, json={'errors': []})
                elif isinstance(result, Exception):
                    mock.post(URL, body=result)
                else:
                    mock.post(URL, json=result)
            return mock.calls

        yield add_responses


@pytest.mark.parametrize('envelope', [lambda result: result, lambda result: {'result': result, 'success': True}])
def test_scribe_by_url(respond, envelope):
    sent = respond(envelope(SCRIBE_RESULT))
    [cue] = cloudflare.CloudflareTranscriber().transcribe_url('https://youtu.be/x', 3, ['Jerma'])
    assert (cue.start, cue.end, cue.text) == (2.42, 2.9, "Okay, I'm here.")
    body = json.loads(sent[0].request.body)
    assert body['model'] == 'elevenlabs/scribe-v3'
    assert body['input']['source_url'] == 'https://youtu.be/x'
    assert body['input']['keyterms'] == ['Jerma']


def test_incomplete_transcription_is_an_error(respond):
    respond({'result': {**SCRIBE_RESULT['result'], 'audio_duration_secs': 60}})
    with pytest.raises(TranscriptionError, match='Only 60 of 3600'):
        cloudflare.CloudflareTranscriber().transcribe_url('https://youtu.be/x', 3600, [])


@pytest.mark.parametrize(
    ('model', 'response', 'text', 'start'),
    [
        ('universal-3.5-pro', UNIVERSAL_RESULT, 'The', 0.032),
        ('whisper-large-v3-turbo', WHISPER_RESULT, 'Picked', 11.36),
    ],
)
def test_other_models(respond, monkeypatch, model, response, text, start):
    respond(response)
    monkeypatch.setattr(cloudflare, 'get_duration', lambda _: 60)
    monkeypatch.setattr(cloudflare, 'extract_chunk', lambda *_: b'audio')
    [cue] = cloudflare.CloudflareTranscriber(model).transcribe_file('x.webm', ['Jerma'])
    assert (cue.text, cue.start) == (text, start)


def test_retries_temporary_errors(respond):
    sent = respond(429, 502, SCRIBE_RESULT)
    assert cloudflare.CloudflareTranscriber().transcribe_url('https://youtu.be/x', 3, [])
    assert len(sent) == 3


def test_url_timeouts_are_not_retried(respond):
    sent = respond(requests.ReadTimeout())
    with pytest.raises(TranscriptionError):
        cloudflare.CloudflareTranscriber().transcribe_url('https://youtu.be/x', 3, [])
    assert len(sent) == 1
    assert cloudflare._create_session(retry_timeouts=False).get_adapter(URL).max_retries.read == 0


def test_failed_youtube_downloads_are_retried(respond, monkeypatch):
    monkeypatch.setattr(cloudflare.time, 'sleep', lambda _: None)
    sent = respond('Failed to download the file from the provided URL', SCRIBE_RESULT)
    assert cloudflare.CloudflareTranscriber().transcribe_url('https://youtu.be/x', 3, [])
    assert len(sent) == 2


def test_long_videos_are_not_sent_by_url(respond):
    sent = respond()
    with pytest.raises(TranscriptionError):
        cloudflare.CloudflareTranscriber().transcribe_url('https://youtu.be/x', cloudflare.MAX_URL_DURATION + 1, [])
    assert len(sent) == 0


def test_missing_credits_are_fatal(respond):
    respond(402)
    with pytest.raises(FatalTranscriptionError):
        cloudflare.CloudflareTranscriber().transcribe_url('https://youtu.be/x', 3, [])


@pytest.mark.parametrize('duration', [5, 600, 605, 611, 1200, 20000])
def test_chunk_ranges(duration):
    ranges = chunk_ranges(duration, 600)
    assert ranges[0][0] == 0
    assert sum(ranges[-1]) == duration
    assert all(start + length - next_start == OVERLAP for (start, length), (next_start, _) in pairwise(ranges))
    assert all(length <= 600 + OVERLAP for _, length in ranges)
