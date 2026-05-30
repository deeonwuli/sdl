from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import spotipy
from spotipy.oauth2 import CacheFileHandler, SpotifyClientCredentials, SpotifyOAuth

_REDIRECT_URI = "http://127.0.0.1:9090"
_CACHE_PATH = Path.home() / ".config" / "sdl" / ".spotify_cache"
_PLAYLIST_SCOPE = "playlist-read-private playlist-read-collaborative"


@dataclass
class TrackInfo:
    title: str
    artists: list[str]
    album: str
    duration_ms: int
    album_art_url: str
    track_number: int
    disc_number: int
    release_year: str


def _make_client(client_id: str, client_secret: str) -> spotipy.Spotify:
    auth = SpotifyClientCredentials(client_id=client_id, client_secret=client_secret)
    return spotipy.Spotify(auth_manager=auth)


def _make_oauth_client(client_id: str, client_secret: str) -> spotipy.Spotify:
    _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    cache_handler = CacheFileHandler(cache_path=str(_CACHE_PATH))
    auth = SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=_REDIRECT_URI,
        scope=_PLAYLIST_SCOPE,
        cache_handler=cache_handler,
        open_browser=True,
    )
    return spotipy.Spotify(auth_manager=auth)


def _parse_track(raw: dict) -> TrackInfo:
    images = raw["album"].get("images", [])
    art_url = images[0]["url"] if images else ""
    release_date = raw["album"].get("release_date", "")
    year = release_date[:4] if release_date else ""
    return TrackInfo(
        title=raw["name"],
        artists=[a["name"] for a in raw["artists"]],
        album=raw["album"]["name"],
        duration_ms=raw["duration_ms"],
        album_art_url=art_url,
        track_number=raw["track_number"],
        disc_number=raw["disc_number"],
        release_year=year,
    )


def get_track(track_id: str, client_id: str, client_secret: str) -> TrackInfo:
    sp = _make_client(client_id, client_secret)
    raw = sp.track(track_id)
    if raw is None:
        raise ValueError(f"Track '{track_id}' not found on Spotify.")
    return _parse_track(raw)


def get_playlist_tracks(
    playlist_id: str, client_id: str, client_secret: str
) -> list[TrackInfo]:
    sp = _make_oauth_client(client_id, client_secret)
    tracks: list[TrackInfo] = []
    results = sp.playlist_items(playlist_id, limit=100)
    while results:
        for item in results["items"]:
            raw = item.get("track") or item.get("item")
            if not raw or not raw.get("id"):
                continue
            tracks.append(_parse_track(raw))
        results = sp.next(results) if results.get("next") else None
    return tracks
