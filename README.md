# sdl — Spotify Downloader

Download Spotify tracks and playlists as MP3 files with full metadata and album art.

## Prerequisites

- Python 3.11+
- ffmpeg

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg
```

## Installation

```bash
pip install git+https://github.com/deeonwuli/spotify-downloader.git
```

> Once published to PyPI: `pipx install sdl-downloader`

## Setup

You need a free Spotify Developer app to get API credentials:

1. Go to [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard)
2. Create an app and add `http://127.0.0.1:9090` as a Redirect URI in the app settings
3. Copy your **Client ID** and **Client Secret**

Then run:

```bash
sdl configure
```

Or set environment variables instead:

```bash
export SPOTIFY_CLIENT_ID=your_client_id
export SPOTIFY_CLIENT_SECRET=your_client_secret
```

## Usage

Use `--output` (or `-o`) to choose where your music is saved. Without it, files are downloaded to the current directory.

```bash
# Download a track to your music library
sdl --output ~/Music "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT"

# Download a playlist to a specific folder
sdl --output ~/Music/Playlists "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M"

# Re-run a playlist and skip tracks already downloaded
sdl https://open.spotify.com/playlist/...   # skips existing files automatically

# Force re-download everything
sdl --overwrite https://open.spotify.com/playlist/...
```

## Options

| Flag             | Default       | Description                          |
| ---------------- | ------------- | ------------------------------------ |
| `--output / -o`  | `.` (current directory) | Output directory            |
| `--format / -f`  | `mp3`         | Audio format (`mp3`, `flac`, `opus`) |
| `--quality / -q` | `320`         | Bitrate in kbps for lossy formats    |
| `--no-art`       | off           | Skip embedding album art             |
| `--overwrite`    | off           | Re-download files that already exist |

## How it works

Spotify's API provides track metadata but no audio. `sdl` fetches the track name, artist, album, and duration from Spotify, searches YouTube Music for the best match (filtered by duration to avoid live versions and remixes), downloads the audio via [yt-dlp](https://github.com/yt-dlp/yt-dlp), converts it to MP3 via ffmpeg, and embeds full ID3 tags including album art.

## Disclaimer

This tool is for personal use only. Downloaded audio is sourced from YouTube and is subject to YouTube's and Spotify's Terms of Service. Only download content you have the right to access. The author is not responsible for any misuse.

## License

MIT
