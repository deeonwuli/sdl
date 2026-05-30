from __future__ import annotations

import os
import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib  # type: ignore[no-redef]

CONFIG_PATH = Path.home() / ".config" / "sdl" / "config.toml"


class ConfigError(Exception):
    pass


def load_credentials() -> tuple[str, str]:
    """Return (client_id, client_secret) from env vars or config file."""
    client_id = os.environ.get("SPOTIFY_CLIENT_ID")
    client_secret = os.environ.get("SPOTIFY_CLIENT_SECRET")

    if client_id and client_secret:
        return client_id, client_secret

    if client_id and not client_secret:
        raise ConfigError("SPOTIFY_CLIENT_ID is set but SPOTIFY_CLIENT_SECRET is missing.")
    if client_secret and not client_id:
        raise ConfigError("SPOTIFY_CLIENT_SECRET is set but SPOTIFY_CLIENT_ID is missing.")

    if CONFIG_PATH.exists():
        with CONFIG_PATH.open("rb") as f:
            data = tomllib.load(f)
        spotify = data.get("spotify", {})
        file_id = spotify.get("client_id", "").strip()
        file_secret = spotify.get("client_secret", "").strip()
        if file_id and file_secret:
            return file_id, file_secret

    raise ConfigError(
        "Spotify credentials not found.\n\n"
        "Set environment variables:\n"
        "  export SPOTIFY_CLIENT_ID=<your-client-id>\n"
        "  export SPOTIFY_CLIENT_SECRET=<your-client-secret>\n\n"
        "Or run:  sdl configure"
    )


def configure() -> None:
    """Interactively write credentials to ~/.config/sdl/config.toml."""
    from rich.prompt import Prompt
    from rich.console import Console

    console = Console()
    console.print("\n[bold]Spotify API Credentials Setup[/bold]")
    console.print(
        "Get your credentials at: [link]https://developer.spotify.com/dashboard[/link]\n"
    )
    console.print(
        "[yellow]Important:[/yellow] In your Spotify app settings, add this Redirect URI:\n"
        "  [bold]http://127.0.0.1:9090[/bold]\n"
        "(Required for downloading private playlists — your browser will open once to authorise.)\n"
    )

    client_id = Prompt.ask("Client ID").strip()
    client_secret = Prompt.ask("Client Secret").strip()

    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(
        f'[spotify]\nclient_id = "{client_id}"\nclient_secret = "{client_secret}"\n'
    )

    console.print(f"\n[green]✓[/green] Credentials saved to {CONFIG_PATH}")
