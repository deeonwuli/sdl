from __future__ import annotations

import yt_dlp

from .spotify import TrackInfo

_PREFERRED_KEYWORDS = {"official", "audio"}
_DURATION_TOLERANCE_S = 5


class MatchError(Exception):
    pass


def find_youtube_url(track: TrackInfo) -> str:
    artist = track.artists[0] if track.artists else ""
    query = f"{artist} {track.title} {track.album}"
    search_url = f"ytsearch5:{query}"

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "skip_download": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(search_url, download=False)

    candidates = info.get("entries", []) if info else []
    spotify_s = track.duration_ms / 1000.0

    filtered = [
        c for c in candidates
        if c and abs((c.get("duration") or 0) - spotify_s) <= _DURATION_TOLERANCE_S
    ]

    if not filtered:
        raise MatchError(
            f"No YouTube match found for '{track.title}' by {artist} "
            f"(duration {spotify_s:.0f}s). All candidates were outside ±{_DURATION_TOLERANCE_S}s."
        )

    def _rank(candidate: dict) -> int:
        title_lower = (candidate.get("title") or "").lower()
        return 0 if any(kw in title_lower for kw in _PREFERRED_KEYWORDS) else 1

    best = sorted(filtered, key=_rank)[0]
    return f"https://www.youtube.com/watch?v={best['id']}"
