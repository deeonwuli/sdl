import pytest
from unittest.mock import patch, MagicMock

from sdl.spotify import TrackInfo
from sdl.matcher import find_youtube_url, MatchError


def _track(duration_ms=240000, title="Let It Happen", album="Currents", artists=None):
    return TrackInfo(
        title=title,
        artists=artists or ["Tame Impala"],
        album=album,
        duration_ms=duration_ms,
        album_art_url="",
        track_number=1,
        disc_number=1,
        release_year="2015",
    )


def _candidate(video_id, title, duration_s):
    return {"id": video_id, "title": title, "duration": duration_s}


def test_search_query_construction():
    track = _track()
    captured = {}

    def fake_extract(url, download=False):
        captured["url"] = url
        return {"entries": [_candidate("vid1", "Official Audio", 240)]}

    with patch("yt_dlp.YoutubeDL") as MockYDL:
        instance = MockYDL.return_value.__enter__.return_value
        instance.extract_info.side_effect = fake_extract
        find_youtube_url(track)

    assert "Tame Impala" in instance.extract_info.call_args[0][0]
    assert "Let It Happen" in instance.extract_info.call_args[0][0]
    assert "Currents" in instance.extract_info.call_args[0][0]


def test_duration_filter_keeps_within_5s():
    track = _track(duration_ms=240000)  # 240s

    candidates = [
        _candidate("v1", "Some Song", 244),   # +4s — keep
        _candidate("v2", "Some Song", 248),   # +8s — discard
        _candidate("v3", "Some Song", 236),   # -4s — keep
    ]

    with patch("yt_dlp.YoutubeDL") as MockYDL:
        instance = MockYDL.return_value.__enter__.return_value
        instance.extract_info.return_value = {"entries": candidates}
        result = find_youtube_url(track)

    assert result in ("https://www.youtube.com/watch?v=v1", "https://www.youtube.com/watch?v=v3")


def test_no_candidates_in_duration_window_raises():
    track = _track(duration_ms=240000)
    candidates = [
        _candidate("v1", "Song", 210),
        _candidate("v2", "Song", 270),
    ]

    with patch("yt_dlp.YoutubeDL") as MockYDL:
        instance = MockYDL.return_value.__enter__.return_value
        instance.extract_info.return_value = {"entries": candidates}
        with pytest.raises(MatchError):
            find_youtube_url(track)


def test_prefers_official_audio_keyword():
    track = _track(duration_ms=240000)
    candidates = [
        _candidate("v1", "Let It Happen - Live", 241),
        _candidate("v2", "Let It Happen Official Audio", 240),
        _candidate("v3", "Let It Happen Cover", 239),
    ]

    with patch("yt_dlp.YoutubeDL") as MockYDL:
        instance = MockYDL.return_value.__enter__.return_value
        instance.extract_info.return_value = {"entries": candidates}
        result = find_youtube_url(track)

    assert result == "https://www.youtube.com/watch?v=v2"


def test_falls_back_to_first_when_no_keywords():
    track = _track(duration_ms=240000)
    candidates = [
        _candidate("v1", "Let It Happen", 241),
        _candidate("v2", "Let It Happen Cover", 240),
    ]

    with patch("yt_dlp.YoutubeDL") as MockYDL:
        instance = MockYDL.return_value.__enter__.return_value
        instance.extract_info.return_value = {"entries": candidates}
        result = find_youtube_url(track)

    assert result == "https://www.youtube.com/watch?v=v1"
