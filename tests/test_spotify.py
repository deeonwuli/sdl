import pytest
from unittest.mock import MagicMock, patch

from sdl.spotify import TrackInfo, _parse_track, get_playlist_tracks


def _raw_track(
    name="Test Track",
    artists=None,
    album_name="Test Album",
    duration_ms=200000,
    track_number=1,
    disc_number=1,
    release_date="2023-01-01",
    images=None,
):
    return {
        "name": name,
        "artists": [{"name": a} for a in (artists or ["Artist A"])],
        "album": {
            "name": album_name,
            "release_date": release_date,
            "images": images or [{"url": "https://example.com/art.jpg"}],
        },
        "duration_ms": duration_ms,
        "track_number": track_number,
        "disc_number": disc_number,
        "id": "abc123",
    }


def test_parse_track_single_artist():
    info = _parse_track(_raw_track(artists=["Frank Ocean"]))
    assert info.artists == ["Frank Ocean"]
    assert info.title == "Test Track"
    assert info.release_year == "2023"


def test_parse_track_multi_artist():
    info = _parse_track(_raw_track(artists=["Drake", "Future"]))
    assert info.artists == ["Drake", "Future"]


def test_parse_track_no_images():
    raw = _raw_track()
    raw["album"]["images"] = []
    info = _parse_track(raw)
    assert info.album_art_url == ""


def test_get_playlist_tracks_paginates():
    page1 = {
        "items": [{"track": {**_raw_track(name=f"Track {i}"), "id": f"id_{i}"}} for i in range(100)],
        "next": "page2",
    }

    page2 = {
        "items": [{"track": {**_raw_track(name="Track 100"), "id": "id_100"}}],
        "next": None,
    }

    mock_sp = MagicMock()
    mock_sp.playlist_items.return_value = page1
    mock_sp.next.side_effect = [page2, None]

    with patch("sdl.spotify._make_oauth_client", return_value=mock_sp):
        tracks = get_playlist_tracks("playlist_id", "id", "secret")

    assert len(tracks) == 101


def test_get_playlist_tracks_skips_local_tracks():
    page = {
        "items": [
            {"track": None},
            {"track": {"id": None, "name": "local", "artists": [], "album": {"name": "", "images": [], "release_date": ""}, "duration_ms": 0, "track_number": 1, "disc_number": 1}},
            {"track": _raw_track()},
        ],
        "next": None,
    }
    page["items"][2]["track"]["id"] = "valid_id"

    mock_sp = MagicMock()
    mock_sp.playlist_items.return_value = page
    mock_sp.next.return_value = None

    with patch("sdl.spotify._make_oauth_client", return_value=mock_sp):
        tracks = get_playlist_tracks("playlist_id", "id", "secret")

    assert len(tracks) == 1
