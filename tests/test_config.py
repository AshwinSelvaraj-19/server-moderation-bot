"""Tests for config/settings.py — defaults, env parsing, validation."""
import os

import pytest

from config.settings import Settings


def test_defaults(monkeypatch, tmp_path):
    monkeypatch.delenv("DISCORD_BOT_TOKEN", raising=False)
    monkeypatch.delenv("GUILD_ID", raising=False)
    monkeypatch.delenv("MODLOG_CHANNEL_ID", raising=False)
    monkeypatch.delenv("PREFIX", raising=False)
    monkeypatch.delenv("WARN_LIMIT", raising=False)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    s = Settings()
    assert s.prefix == "!"
    assert s.warn_limit == 3
    assert s.guild_id is None
    assert s.modlog_channel_id is None
    assert s.db_path == tmp_path / "heaven_moderation.db"


def test_env_parsing(monkeypatch, tmp_path):
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "fake-token")
    monkeypatch.setenv("GUILD_ID", "123456789")
    monkeypatch.setenv("MODLOG_CHANNEL_ID", "987654321")
    monkeypatch.setenv("PREFIX", "?")
    monkeypatch.setenv("WARN_LIMIT", "5")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    s = Settings()
    assert s.discord_token == "fake-token"
    assert s.guild_id == 123456789
    assert s.modlog_channel_id == 987654321
    assert s.prefix == "?"
    assert s.warn_limit == 5


def test_invalid_numbers_fall_back_to_defaults(monkeypatch, tmp_path):
    monkeypatch.setenv("GUILD_ID", "not-a-number")
    monkeypatch.setenv("WARN_LIMIT", "nope")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    s = Settings()
    assert s.guild_id is None
    assert s.warn_limit == 3


def test_validate_rejects_missing_token(monkeypatch, tmp_path):
    monkeypatch.delenv("DISCORD_BOT_TOKEN", raising=False)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    s = Settings()
    with pytest.raises(ValueError):
        s.validate()


def test_validate_rejects_placeholder_token(monkeypatch, tmp_path):
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "your_bot_token_here")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    s = Settings()
    with pytest.raises(ValueError):
        s.validate()


def test_validate_accepts_real_token(monkeypatch, tmp_path):
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "real-looking-token")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    s = Settings()
    assert s.validate() is True


def test_as_dict_never_includes_token(monkeypatch, tmp_path):
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "super-secret-token")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    s = Settings()
    summary = s.as_dict()
    assert "super-secret-token" not in str(summary)
    assert summary["token_set"] is True
