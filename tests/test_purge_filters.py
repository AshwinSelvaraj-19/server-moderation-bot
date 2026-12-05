"""Tests for the advanced purge filters (bot/purge_filters.py)."""
from types import SimpleNamespace

import pytest

from bot.purge_filters import (build_purge_check, collect_purge_targets,
                               is_bot_message, is_from_user, is_link_message)


def _msg(content="", author_id=1, bot=False):
    return SimpleNamespace(content=content,
                           author=SimpleNamespace(id=author_id, bot=bot))


def test_is_link_message():
    assert is_link_message("check https://example.com out") is True
    assert is_link_message("see www.example.com") is True
    assert is_link_message("join discord.gg/abc123") is True
    assert is_link_message("https://discord.com/invite/xyz") is True
    assert is_link_message("no links here") is False
    assert is_link_message("") is False
    assert is_link_message("http is not a link without ://") is False


def test_is_bot_message_and_is_from_user():
    assert is_bot_message(SimpleNamespace(bot=True)) is True
    assert is_bot_message(SimpleNamespace(bot=False)) is False
    assert is_from_user(SimpleNamespace(id=42), 42) is True
    assert is_from_user(SimpleNamespace(id=42), 7) is False


def test_build_purge_check_kinds():
    all_check = build_purge_check("all")
    assert all_check(_msg("anything")) is True
    user_check = build_purge_check("user", user_id=9)
    assert user_check(_msg(author_id=9)) is True
    assert user_check(_msg(author_id=8)) is False
    links_check = build_purge_check("links")
    assert links_check(_msg("https://x.co")) is True
    assert links_check(_msg("plain")) is False
    bots_check = build_purge_check("bots")
    assert bots_check(_msg(bot=True)) is True
    assert bots_check(_msg(bot=False)) is False
    with pytest.raises(ValueError):
        build_purge_check("user")  # user_id required
    with pytest.raises(ValueError):
        build_purge_check("nope")


def test_collect_purge_targets():
    messages = [
        _msg("hello"),
        _msg("https://a.co"),
        _msg("world"),
        _msg("https://b.co"),
        _msg("https://c.co"),
    ]
    check = build_purge_check("links")
    targets = collect_purge_targets(messages, check, 2)
    assert len(targets) == 2
    assert targets[0].content == "https://a.co"
    assert targets[1].content == "https://b.co"
    # Asking for more than exist returns only the matches.
    assert len(collect_purge_targets(messages, check, 100)) == 3
    assert collect_purge_targets([], check, 5) == []
