"""Tests for reaction roles (bot/reaction_roles.py): emoji keys + store."""
from types import SimpleNamespace

import pytest

from bot.reaction_roles import (ReactionRoleStore, emoji_key,
                                parse_custom_emoji)


def test_emoji_key_unicode():
    assert emoji_key("🔥") == "🔥"
    assert emoji_key("👍") == "👍"


def test_emoji_key_custom_string():
    assert emoji_key("<:pepe:123456>") == "<:pepe:123456>"
    assert emoji_key("<a:dance:987>") == "<a:dance:987>"
    assert emoji_key("  <:pepe:123456>  ") == "<:pepe:123456>"


def test_emoji_key_partial_emoji():
    custom = SimpleNamespace(is_custom_emoji=lambda: True, name="pepe",
                             id=123456, animated=False)
    assert emoji_key(custom) == "<:pepe:123456>"
    animated = SimpleNamespace(is_custom_emoji=lambda: True, name="dance",
                               id=987, animated=True)
    assert emoji_key(animated) == "<a:dance:987>"
    class _UnicodeEmoji:
        def is_custom_emoji(self):
            return False

        def __str__(self):
            return "🔥"

    assert emoji_key(_UnicodeEmoji()) == "🔥"


def test_emoji_key_rejects_garbage():
    with pytest.raises(ValueError):
        emoji_key("")
    with pytest.raises(ValueError):
        emoji_key("not-an-emoji")
    with pytest.raises(ValueError):
        emoji_key(None)


def test_parse_custom_emoji():
    assert parse_custom_emoji("<:pepe:123>") == {"name": "pepe", "id": 123,
                                                 "animated": False}
    assert parse_custom_emoji("<a:dance:9>") == {"name": "dance", "id": 9,
                                                 "animated": True}
    assert parse_custom_emoji("🔥") is None
    assert parse_custom_emoji("garbage") is None


def test_store_bind_list_unbind():
    store = ReactionRoleStore(":memory:")
    store.bind(1, 100, "🔥", 50)
    store.bind(1, 100, "<:pepe:123>", 51)
    assert store.get_role(1, 100, "🔥") == 50
    assert store.get_role(1, 100, "<:pepe:123>") == 51
    assert store.get_role(1, 100, "👍") is None
    assert store.get_role(1, 999, "🔥") is None
    assert len(store.list_for_guild(1)) == 2
    assert len(store.list_for_message(1, 100)) == 2
    # Rebinding the same emoji replaces the role.
    store.bind(1, 100, "🔥", 55)
    assert store.get_role(1, 100, "🔥") == 55
    assert len(store.list_for_guild(1)) == 2
    assert store.unbind(1, 100, "🔥") is True
    assert store.get_role(1, 100, "🔥") is None
    assert store.unbind(1, 100, "🔥") is False
    store.close()


def test_store_custom_emoji_key_normalisation():
    store = ReactionRoleStore(":memory:")
    store.bind(1, 100, "<:pepe:123>", 50)
    # The same emoji written with different spacing still matches.
    assert store.get_role(1, 100, "  <:pepe:123>  ") == 50
    store.close()
