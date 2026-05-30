from __future__ import annotations

import urllib.request
from pathlib import Path

from mutagen.id3 import (
    APIC,
    ID3,
    TALB,
    TDRC,
    TIT2,
    TPE1,
    TRCK,
    ID3NoHeaderError,
)
from mutagen.mp3 import MP3

from .spotify import TrackInfo


def tag_file(path: Path, track: TrackInfo, *, embed_art: bool = True) -> None:
    try:
        tags = ID3(str(path))
    except ID3NoHeaderError:
        tags = ID3()

    tags["TIT2"] = TIT2(encoding=3, text=track.title)
    tags["TPE1"] = TPE1(encoding=3, text=", ".join(track.artists))
    tags["TALB"] = TALB(encoding=3, text=track.album)
    tags["TDRC"] = TDRC(encoding=3, text=track.release_year)
    tags["TRCK"] = TRCK(encoding=3, text=str(track.track_number))

    if embed_art and track.album_art_url:
        try:
            with urllib.request.urlopen(track.album_art_url, timeout=10) as resp:
                art_data = resp.read()
            tags["APIC"] = APIC(
                encoding=3,
                mime="image/jpeg",
                type=3,
                desc="Cover",
                data=art_data,
            )
        except Exception as exc:
            import warnings
            warnings.warn(f"Could not fetch album art: {exc}", stacklevel=2)

    tags.save(str(path))
