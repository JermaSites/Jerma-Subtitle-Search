from jerma_subtitles import youtube
from jerma_subtitles.youtube import Video


def make_video(video_id: str, duration: int) -> Video:
    return Video(video_id, f'https://youtu.be/{video_id}', video_id, duration, 'youtube')


def test_missing_durations_come_from_playlists(monkeypatch):
    monkeypatch.setattr(youtube, 'list_videos', lambda *_: [make_video('one', 60), make_video('two', 120)])
    videos = [make_video('one', 0), make_video('two', 100), make_video('three', 0)]
    assert [video.duration for video in youtube.add_missing_durations(videos, [])] == [60, 100, 0]
