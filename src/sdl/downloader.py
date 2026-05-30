from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import yt_dlp

from .spotify import TrackInfo

_ILLEGAL_CHARS = re.compile(r'[/\\:*?"<>|]')


@dataclass
class DownloadResult:
    status: Literal["downloaded", "skipped", "failed"]
    path: Path | None = None
    error: str | None = None


def check_ffmpeg() -> None:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError(
            "ffmpeg is required but was not found on PATH.\n\n"
            "Install it with:\n"
            "  macOS:  brew install ffmpeg\n"
            "  Ubuntu: sudo apt install ffmpeg\n"
            "  Windows: https://ffmpeg.org/download.html"
        )


def target_path(track: TrackInfo, output_dir: Path, ext: str = "mp3") -> Path:
    artist = track.artists[0] if track.artists else "Unknown Artist"
    safe_artist = _ILLEGAL_CHARS.sub("", artist).strip()
    safe_title = _ILLEGAL_CHARS.sub("", track.title).strip()
    filename = f"{safe_artist} - {safe_title}.{ext}"
    return output_dir / filename


def download(
    track: TrackInfo,
    youtube_url: str,
    output_dir: Path,
    *,
    overwrite: bool = False,
    quality: str = "320",
    fmt: str = "mp3",
) -> DownloadResult:
    output_dir.mkdir(parents=True, exist_ok=True)
    dest = target_path(track, output_dir, fmt)

    if dest.exists() and not overwrite:
        return DownloadResult(status="skipped", path=dest)

    outtmpl = str(output_dir / f"{dest.stem}.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": fmt,
                "preferredquality": quality,
            }
        ],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([youtube_url])
        return DownloadResult(status="downloaded", path=dest)
    except Exception as exc:
        return DownloadResult(status="failed", error=str(exc))
