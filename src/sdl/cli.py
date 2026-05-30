from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Optional

import typer
import spotipy
from spotipy.oauth2 import SpotifyOauthError
from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, MofNCompleteColumn, Progress, TextColumn
from rich.text import Text

from . import __version__
from .config import ConfigError, configure as _configure, load_credentials
from .downloader import DownloadResult, check_ffmpeg, download as _download_audio, target_path
from .matcher import MatchError, find_youtube_url
from .spotify import TrackInfo, get_playlist_tracks, get_track
from .tagger import tag_file

_TRACK_RE = re.compile(r"open\.spotify\.com/track/([A-Za-z0-9]+)")
_PLAYLIST_RE = re.compile(r"open\.spotify\.com/playlist/([A-Za-z0-9]+)")
_SPOTIFY_URL_RE = re.compile(r"open\.spotify\.com/")


def _rewrite_argv_for_url() -> None:
    """Allow `sdl <url>` by silently routing to `sdl download <url>`."""
    for i, arg in enumerate(sys.argv[1:], 1):
        if _SPOTIFY_URL_RE.search(arg):
            sys.argv.insert(i, "download")
            return


_rewrite_argv_for_url()

app = typer.Typer(
    name="sdl",
    help="Download Spotify tracks and playlists as high-quality MP3 files.",
    add_completion=False,
    no_args_is_help=True,
)
console = Console()
err_console = Console(stderr=True)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"sdl {__version__}")
        raise typer.Exit()


def _check_startup() -> None:
    try:
        check_ffmpeg()
    except RuntimeError as exc:
        err_console.print(Panel(str(exc), title="[red]Missing dependency[/red]", border_style="red"))
        raise typer.Exit(code=1)


def _print_result(result: DownloadResult, track: TrackInfo) -> None:
    name = f"{track.artists[0]} - {track.title}" if track.artists else track.title
    if result.status == "downloaded":
        size = f"{result.path.stat().st_size / 1_048_576:.1f} MB" if result.path else ""
        console.print(
            Panel(
                f"[bold]{name}[/bold]\n{result.path}  {size}",
                title="[green]Downloaded[/green]",
                border_style="green",
            )
        )
    elif result.status == "skipped":
        console.print(Text(f"  ↓ skipped  {name}  (already exists)", style="dim"))
    else:
        err_console.print(
            Panel(
                f"[bold]{name}[/bold]\n{result.error}",
                title="[red]Failed[/red]",
                border_style="red",
            )
        )


@app.callback()
def callback(
    version: Optional[bool] = typer.Option(None, "--version", callback=_version_callback, is_eager=True),
) -> None:
    pass


@app.command()
def configure() -> None:
    """Interactively save Spotify API credentials to ~/.config/sdl/config.toml."""
    _configure()


@app.command(hidden=True)
def download(
    url: str = typer.Argument(..., help="Spotify track or playlist URL"),
    output: Path = typer.Option(Path("."), "--output", "-o", help="Output directory"),
    fmt: str = typer.Option("mp3", "--format", "-f", help="Audio format: mp3, flac, opus"),
    quality: str = typer.Option("320", "--quality", "-q", help="Bitrate for lossy formats (e.g. 320)"),
    no_art: bool = typer.Option(False, "--no-art", help="Skip album art embedding"),
    overwrite: bool = typer.Option(False, "--overwrite", help="Re-download existing files"),
) -> None:
    """Download a Spotify track or playlist as high-quality audio."""
    track_m = _TRACK_RE.search(url)
    playlist_m = _PLAYLIST_RE.search(url)

    if not track_m and not playlist_m:
        err_console.print(
            Panel(
                f"Unrecognised URL: {url}\n\nSupported:\n"
                "  open.spotify.com/track/<id>\n"
                "  open.spotify.com/playlist/<id>",
                title="[red]Invalid URL[/red]",
                border_style="red",
            )
        )
        raise typer.Exit(code=1)

    _check_startup()

    try:
        client_id, client_secret = load_credentials()
    except ConfigError as exc:
        err_console.print(Panel(str(exc), title="[red]Credentials missing[/red]", border_style="red"))
        raise typer.Exit(code=1)

    if track_m:
        _download_track(track_m.group(1), client_id, client_secret, output, fmt, quality, no_art, overwrite)
    else:
        _download_playlist(playlist_m.group(1), client_id, client_secret, output, fmt, quality, no_art, overwrite)


def _download_track(
    track_id: str,
    client_id: str,
    client_secret: str,
    output: Path,
    fmt: str,
    quality: str,
    no_art: bool,
    overwrite: bool,
) -> None:
    with console.status("Fetching track metadata…"):
        try:
            track = get_track(track_id, client_id, client_secret)
        except (spotipy.SpotifyException, SpotifyOauthError) as exc:
            err_console.print(Panel(f"Spotify API error: {exc}", title="[red]Spotify Error[/red]", border_style="red"))
            raise typer.Exit(code=1)

    dest = target_path(track, output, fmt)
    if dest.exists() and not overwrite:
        _print_result(DownloadResult(status="skipped", path=dest), track)
        return

    with console.status(f"Matching '{track.title}' on YouTube…"):
        try:
            yt_url = find_youtube_url(track)
        except MatchError as exc:
            err_console.print(Panel(str(exc), title="[red]Match failed[/red]", border_style="red"))
            raise typer.Exit(code=1)

    with console.status("Downloading…"):
        result = _download_audio(track, yt_url, output, overwrite=overwrite, quality=quality, fmt=fmt)

    if result.status == "downloaded" and result.path:
        tag_file(result.path, track, embed_art=not no_art)

    _print_result(result, track)


def _download_playlist(
    playlist_id: str,
    client_id: str,
    client_secret: str,
    output: Path,
    fmt: str,
    quality: str,
    no_art: bool,
    overwrite: bool,
) -> None:
    with console.status("Fetching playlist tracks…"):
        try:
            tracks = get_playlist_tracks(playlist_id, client_id, client_secret)
        except (spotipy.SpotifyException, SpotifyOauthError) as exc:
            err_console.print(Panel(f"Spotify API error: {exc}", title="[red]Spotify Error[/red]", border_style="red"))
            raise typer.Exit(code=1)

    if not tracks:
        console.print("[yellow]Playlist is empty or contains no downloadable tracks.[/yellow]")
        return

    downloaded = skipped = failed = 0

    with Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Downloading playlist", total=len(tracks))

        for track in tracks:
            progress.update(task, description=f"[cyan]{track.title[:40]}[/cyan]")

            dest = target_path(track, output, fmt)
            if dest.exists() and not overwrite:
                result = DownloadResult(status="skipped", path=dest)
            else:
                try:
                    yt_url = find_youtube_url(track)
                    result = _download_audio(track, yt_url, output, overwrite=overwrite, quality=quality, fmt=fmt)
                    if result.status == "downloaded" and result.path:
                        tag_file(result.path, track, embed_art=not no_art)
                except MatchError as exc:
                    result = DownloadResult(status="failed", error=str(exc))
                except Exception as exc:
                    result = DownloadResult(status="failed", error=str(exc))

            if result.status == "downloaded":
                downloaded += 1
            elif result.status == "skipped":
                skipped += 1
                progress.console.print(
                    Text(f"  ↓ skipped  {track.artists[0]} - {track.title}  (already exists)", style="dim")
                )
            else:
                failed += 1
                progress.console.print(
                    Text(f"  ✗ failed   {track.artists[0]} - {track.title}  {result.error}", style="red")
                )

            progress.advance(task)

    parts = []
    if downloaded:
        parts.append(f"[green]{downloaded} downloaded[/green]")
    if skipped:
        parts.append(f"[dim]{skipped} skipped[/dim]")
    if failed:
        parts.append(f"[red]{failed} failed[/red]")
    console.print(f"\n{', '.join(parts)}")
