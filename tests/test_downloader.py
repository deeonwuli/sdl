import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from sdl.spotify import TrackInfo
from sdl.downloader import target_path, download, DownloadResult


def _track(title="HUMBLE.", artists=None):
    return TrackInfo(
        title=title,
        artists=artists or ["Kendrick Lamar"],
        album="DAMN.",
        duration_ms=177000,
        album_art_url="",
        track_number=8,
        disc_number=1,
        release_year="2017",
    )


def test_target_path_standard(tmp_path):
    track = _track()
    path = target_path(track, tmp_path)
    assert path == tmp_path / "Kendrick Lamar - HUMBLE..mp3"


def test_target_path_sanitizes_slash(tmp_path):
    track = _track(artists=["AC/DC"])
    path = target_path(track, tmp_path)
    assert "/" not in path.name
    assert "ACDC" in path.name


def test_target_path_sanitizes_colon(tmp_path):
    track = _track(title="A:B")
    path = target_path(track, tmp_path)
    assert ":" not in path.name


def test_skip_existing_returns_skipped(tmp_path):
    track = _track()
    dest = target_path(track, tmp_path)
    dest.touch()

    result = download(track, "https://yt.example.com", tmp_path, overwrite=False)
    assert result.status == "skipped"
    assert result.path == dest


def test_skip_existing_overwrite_proceeds(tmp_path):
    track = _track()
    dest = target_path(track, tmp_path)
    dest.touch()

    with patch("yt_dlp.YoutubeDL") as MockYDL:
        instance = MockYDL.return_value.__enter__.return_value
        instance.download.return_value = None
        result = download(track, "https://yt.example.com", tmp_path, overwrite=True)

    assert result.status == "downloaded"


def test_download_creates_output_dir(tmp_path):
    track = _track()
    new_dir = tmp_path / "subdir" / "music"

    with patch("yt_dlp.YoutubeDL") as MockYDL:
        instance = MockYDL.return_value.__enter__.return_value
        instance.download.return_value = None
        download(track, "https://yt.example.com", new_dir, overwrite=False)

    assert new_dir.exists()


def test_download_failure_returns_failed(tmp_path):
    track = _track()

    with patch("yt_dlp.YoutubeDL") as MockYDL:
        instance = MockYDL.return_value.__enter__.return_value
        instance.download.side_effect = Exception("Network error")
        result = download(track, "https://yt.example.com", tmp_path, overwrite=False)

    assert result.status == "failed"
    assert "Network error" in result.error
