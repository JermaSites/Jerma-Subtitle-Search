import pytest

from jerma_subtitles.paths import VIDEOS_JSON
from jerma_subtitles.videos_json import build_entry, load_videos, save_videos, parse_duration, format_duration

INFO = {
    'id': 'u3JlXhXXA-Q',
    'title': 'Jerma Streams - 700,000 Games',
    'duration': 505,
    'thumbnail': 'https://i.ytimg.com/vi/u3JlXhXXA-Q/hqdefault.jpg?sqp=abc',
    'upload_date': '20160109',
}


def test_build_entry():
    assert build_entry({**INFO, 'description': 'The stream was "Games" (streamed/recorded on Novmeber 3rd 2015)'}) == {
        'id': 'u3JlXhXXA-Q',
        'title': '700,000 Games',
        'duration': '8:25',
        'thumbnail': 'https://i.ytimg.com/vi/u3JlXhXXA-Q/hqdefault.jpg',
        'upload_date': '2016-01-09',
        'stream_title': 'Games',
        'stream_date': '2015-11-03',
    }


def test_dates_outside_of_his_career_are_ignored():
    assert build_entry({**INFO, 'description': 'From 1985'})['stream_date'] is None


def test_missing_info():
    with pytest.raises(ValueError, match='duration'):
        build_entry({**INFO, 'duration': 0})


def test_durations_match_existing_ones():
    durations = {video['duration'] for video in load_videos(VIDEOS_JSON)}
    assert [duration for duration in durations if format_duration(parse_duration(duration)) != duration] == []


def test_saving_keeps_the_format(tmp_path):
    path = tmp_path / 'videos.json'
    save_videos(path, load_videos(VIDEOS_JSON))
    assert path.read_text(encoding='utf-8') == VIDEOS_JSON.read_text(encoding='utf-8')
