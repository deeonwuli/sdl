import pytest
import struct
from pathlib import Path
from unittest.mock import patch

from sdl.spotify import TrackInfo
from sdl.tagger import tag_file


def _track(artists=None, art_url="https://example.com/art.jpg"):
    return TrackInfo(
        title="Test Song",
        artists=artists or ["Frank Ocean"],
        album="Blonde",
        duration_ms=300000,
        album_art_url=art_url,
        track_number=3,
        disc_number=1,
        release_year="2016",
    )


def _make_minimal_mp3(path: Path) -> None:
    """Write a minimal valid MP3 file (ID3 header + silent frame)."""
    # Minimal ID3v2.3 header (10 bytes) + one silent MPEG frame
    id3_header = b"ID3" + b"\x03\x00" + b"\x00" + b"\x00\x00\x00\x00"
    # Minimal MPEG1 Layer3 silent frame header
    mp3_frame = bytes([0xFF, 0xFB, 0x90, 0x00]) + bytes(413)
    path.write_bytes(id3_header + mp3_frame)


def test_tags_written_single_artist(tmp_path):
    mp3 = tmp_path / "song.mp3"
    _make_minimal_mp3(mp3)
    track = _track(artists=["Frank Ocean"], art_url="")

    tag_file(mp3, track, embed_art=False)

    from mutagen.id3 import ID3
    tags = ID3(str(mp3))
    assert str(tags["TIT2"]) == "Test Song"
    assert str(tags["TPE1"]) == "Frank Ocean"
    assert str(tags["TALB"]) == "Blonde"
    assert str(tags["TDRC"]) == "2016"
    assert str(tags["TRCK"]) == "3"


def test_tags_written_multi_artist(tmp_path):
    mp3 = tmp_path / "song.mp3"
    _make_minimal_mp3(mp3)
    track = _track(artists=["Drake", "Future"], art_url="")

    tag_file(mp3, track, embed_art=False)

    from mutagen.id3 import ID3
    tags = ID3(str(mp3))
    assert str(tags["TPE1"]) == "Drake, Future"


def test_no_art_flag_skips_fetch(tmp_path):
    mp3 = tmp_path / "song.mp3"
    _make_minimal_mp3(mp3)
    track = _track()

    with patch("urllib.request.urlopen") as mock_open:
        tag_file(mp3, track, embed_art=False)
        mock_open.assert_not_called()


def test_art_fetch_failure_is_non_fatal(tmp_path):
    mp3 = tmp_path / "song.mp3"
    _make_minimal_mp3(mp3)
    track = _track()

    with patch("urllib.request.urlopen", side_effect=Exception("timeout")):
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            tag_file(mp3, track, embed_art=True)
        assert any("album art" in str(warning.message).lower() for warning in w)

    from mutagen.id3 import ID3
    tags = ID3(str(mp3))
    assert "APIC:Cover" not in tags
