import os
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path

from sdl.config import load_credentials, ConfigError, CONFIG_PATH


def test_loads_from_env_vars(monkeypatch):
    monkeypatch.setenv("SPOTIFY_CLIENT_ID", "env_id")
    monkeypatch.setenv("SPOTIFY_CLIENT_SECRET", "env_secret")
    cid, csec = load_credentials()
    assert cid == "env_id"
    assert csec == "env_secret"


def test_env_vars_take_priority_over_config(monkeypatch, tmp_path):
    monkeypatch.setenv("SPOTIFY_CLIENT_ID", "env_id")
    monkeypatch.setenv("SPOTIFY_CLIENT_SECRET", "env_secret")
    config = tmp_path / "config.toml"
    config.write_text('[spotify]\nclient_id = "file_id"\nclient_secret = "file_secret"\n')
    with patch("sdl.config.CONFIG_PATH", config):
        cid, csec = load_credentials()
    assert cid == "env_id"


def test_partial_env_vars_raises(monkeypatch):
    monkeypatch.setenv("SPOTIFY_CLIENT_ID", "only_id")
    monkeypatch.delenv("SPOTIFY_CLIENT_SECRET", raising=False)
    with pytest.raises(ConfigError, match="SPOTIFY_CLIENT_SECRET is missing"):
        load_credentials()


def test_falls_back_to_config_file(monkeypatch, tmp_path):
    monkeypatch.delenv("SPOTIFY_CLIENT_ID", raising=False)
    monkeypatch.delenv("SPOTIFY_CLIENT_SECRET", raising=False)
    config = tmp_path / "config.toml"
    config.write_text('[spotify]\nclient_id = "file_id"\nclient_secret = "file_secret"\n')
    with patch("sdl.config.CONFIG_PATH", config):
        cid, csec = load_credentials()
    assert cid == "file_id"
    assert csec == "file_secret"


def test_raises_config_error_when_nothing_found(monkeypatch, tmp_path):
    monkeypatch.delenv("SPOTIFY_CLIENT_ID", raising=False)
    monkeypatch.delenv("SPOTIFY_CLIENT_SECRET", raising=False)
    missing = tmp_path / "nonexistent.toml"
    with patch("sdl.config.CONFIG_PATH", missing):
        with pytest.raises(ConfigError, match="sdl configure"):
            load_credentials()


def test_configure_writes_config_file(tmp_path, monkeypatch):
    config = tmp_path / "sdl" / "config.toml"
    monkeypatch.setattr("sdl.config.CONFIG_PATH", config)

    with patch("rich.prompt.Prompt.ask", side_effect=["test_id", "test_secret"]):
        from sdl.config import configure
        configure()

    assert config.exists()
    content = config.read_text()
    assert "test_id" in content
    assert "test_secret" in content


def test_configure_overwrites_existing_file(tmp_path, monkeypatch):
    config = tmp_path / "sdl" / "config.toml"
    config.parent.mkdir(parents=True)
    config.write_text('[spotify]\nclient_id = "old"\nclient_secret = "old"\n')
    monkeypatch.setattr("sdl.config.CONFIG_PATH", config)

    with patch("rich.prompt.Prompt.ask", side_effect=["new_id", "new_secret"]):
        from sdl.config import configure
        configure()

    content = config.read_text()
    assert "new_id" in content
    assert "old" not in content
