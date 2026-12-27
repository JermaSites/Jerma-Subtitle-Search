import pytest

from jerma_subtitles import fetch
from jerma_subtitles.srt import Cue
from jerma_subtitles.youtube import Video
from jerma_subtitles.transcribers import FatalTranscriptionError

VIDEOS = [Video(name, f'https://youtu.be/{name}', name, 3600, 'youtube') for name in ('one', 'two', 'three')]


@pytest.fixture
def fetcher(monkeypatch, tmp_path):
    for name in ('DOWNLOADED_LOG', 'UNAVAILABLE_LOG', 'REFINED_LOG'):
        monkeypatch.setattr(fetch, name, tmp_path / name)
    monkeypatch.setattr(fetch, 'write_refined_log', lambda _: None)
    info = {'title': 'Title', 'duration': 60, 'thumbnail': 'x', 'upload_date': '20260101', 'description': ''}
    monkeypatch.setattr(fetch, 'get_info', lambda video, _: {**info, 'id': video.id})
    return fetch.Fetcher(None, tmp_path, tmp_path / 'videos.json', tmp_path)


def test_limit_skips_finished_videos(fetcher, tmp_path):
    (tmp_path / 'DOWNLOADED_LOG').write_text('youtube one\n')
    assert [video.id for video in fetch.select_new(VIDEOS, 1)] == ['two']
    assert [video.id for video in fetch.select_new(VIDEOS, None)] == ['two', 'three']


@pytest.mark.parametrize('error', [RuntimeError('download blocked'), FatalTranscriptionError('no credits')])
def test_finished_videos_survive_later_failures(fetcher, monkeypatch, tmp_path, error):
    def get_cues(video):
        if video.id == 'two':
            raise error
        return [Cue(0, 1, 'Hello')]

    monkeypatch.setattr(fetcher, '_get_cues', get_cues)
    assert fetch.fetch_all(fetcher, VIDEOS[:2])
    assert (tmp_path / 'Title [one].en.srt').exists()
    assert (tmp_path / 'DOWNLOADED_LOG').read_text() == 'youtube one\n'


def test_fails_if_every_video_failed(fetcher, monkeypatch):
    def get_cues(_):
        raise RuntimeError('download blocked')

    monkeypatch.setattr(fetcher, '_get_cues', get_cues)
    assert not fetch.fetch_all(fetcher, VIDEOS)
