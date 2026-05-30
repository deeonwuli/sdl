# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`sdl` is a Python CLI tool that downloads Spotify tracks and playlists as MP3 files. Spotify's API provides metadata only; audio is sourced from YouTube via `yt-dlp`, matched by track name + artist + duration, then converted to MP3 320kbps via ffmpeg. Every downloaded file gets full ID3 tags (title, artist, album, year, track number, album art).

## Setup

```bash
# Create and activate virtual environment (system Python lacks write perms)
python3 -m venv .venv
source .venv/bin/activate

# Install in editable mode with all deps
pip install -e ".[dev]"

# System dependency (required for audio conversion)
brew install ffmpeg   # macOS
# apt install ffmpeg  # Debian/Ubuntu

# Credentials (either env vars or config file)
export SPOTIFY_CLIENT_ID=...
export SPOTIFY_CLIENT_SECRET=...
# OR run: sdl configure
```

## Commands

```bash
# Run the CLI
sdl <spotify-url>
sdl --help

# Run all tests
pytest

# Run a single test file
pytest tests/test_matcher.py

# Run a single test
pytest tests/test_matcher.py::test_duration_filter

# Type check
mypy src/

# Lint
ruff check src/ tests/
```

## Architecture

```
src/sdl/
├── cli.py        # Entry point. Parses URL type (track/playlist), drives the
│                 # download loop, renders rich progress/summary output.
├── config.py     # Credential resolution: env vars → ~/.config/sdl/config.toml.
│                 # Also handles the `sdl configure` interactive setup subcommand.
├── spotify.py    # spotipy wrapper. Returns TrackInfo dataclasses. Handles
│                 # Spotify pagination for playlists (100 tracks/page).
├── matcher.py    # Resolves a TrackInfo to a YouTube URL. Searches ytmusic
│                 # (ytsearch5:), filters candidates by duration ±5s, prefers
│                 # titles containing "official" or "audio".
├── downloader.py # yt-dlp Python API wrapper. Computes the deterministic output
│                 # path {Artist} - {Title}.mp3 and checks for existence before
│                 # any network call (skip-existing / resumable behaviour).
│                 # Returns DownloadResult(status=downloaded|skipped|failed, path).
└── tagger.py     # mutagen ID3 writer. Fetches album art URL and embeds APIC frame.
```

**Data flow for a single track:**
`cli.py` → `spotify.py` (fetch metadata) → `downloader.py` (check skip, else `matcher.py` → yt-dlp download + ffmpeg convert) → `tagger.py` (embed tags).

**Skip-existing logic** lives entirely in `downloader.py::target_path()`. The path is computed from Spotify metadata before any network call. If the file exists and `--overwrite` is not set, `downloader.py` returns `DownloadResult(status="skipped")` immediately — no YouTube search, no download.

## Key constraints

- `ffmpeg` must be on PATH — `cli.py` checks at startup and raises a clear error with install instructions if missing.
- Spotify credentials are required — `config.py` raises `ConfigError` with setup instructions if neither env vars nor config file are found.
- yt-dlp is used via its **Python API** (`yt_dlp.YoutubeDL`), not as a subprocess, so errors surface as exceptions rather than stderr parsing.
- Output filenames are sanitized (strip `/ \ : * ? " < > |`) to be filesystem-safe across platforms.
