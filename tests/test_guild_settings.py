"""Tests for the per-guild settings store (bot/guild_settings.py)."""
from bot.guild_settings import (DEFAULT_SETTINGS, GuildSettingsStore,
                                effective_automod_config)
from bot.warns import DEFAULT_LADDER


def test_defaults_when_nothing_stored():
    store = GuildSettingsStore(":memory:")
    cfg = store.get_settings(1)
    assert cfg["modlog_channel_id"] is None
    assert cfg["warn_limit"] is None
    assert cfg["antinuke"]["enabled"] is True
    assert cfg["antinuke"]["thresholds"]["ban"] == 3
    assert cfg["log"]["message_delete"] is True
    assert cfg["quarantine_role_id"] is None
    assert cfg["automod"] == {}
    store.close()


def test_update_and_get_round_trip():
    store = GuildSettingsStore(":memory:")
    store.update_settings(1, {"modlog_channel_id": 12345})
    assert store.get_settings(1)["modlog_channel_id"] == 12345
    # Other guilds are untouched.
    assert store.get_settings(2)["modlog_channel_id"] is None
    store.close()


def test_updates_deep_merge():
    store = GuildSettingsStore(":memory:")
    store.update_settings(1, {"antinuke": {"thresholds": {"ban": 2}}})
    cfg = store.get_settings(1)
    assert cfg["antinuke"]["thresholds"]["ban"] == 2
    assert cfg["antinuke"]["thresholds"]["channel_delete"] == 3  # untouched
    assert cfg["antinuke"]["enabled"] is True
    assert cfg["log"]["message_delete"] is True
    store.close()


def test_reset_settings():
    store = GuildSettingsStore(":memory:")
    store.update_settings(1, {"modlog_channel_id": 999})
    store.reset_settings(1)
    assert store.get_settings(1)["modlog_channel_id"] is None
    store.close()


def test_modlog_channel_id_falls_back_to_env():
    store = GuildSettingsStore(":memory:")
    assert store.modlog_channel_id(1, env_fallback=777) == 777
    store.update_settings(1, {"modlog_channel_id": 555})
    assert store.modlog_channel_id(1, env_fallback=777) == 555
    store.close()


def test_warn_limit_falls_back_to_env():
    store = GuildSettingsStore(":memory:")
    assert store.warn_limit(1, env_fallback=3) == 3
    store.update_settings(1, {"warn_limit": 5})
    assert store.warn_limit(1, env_fallback=3) == 5
    store.close()


def test_escalation_ladder_default_and_override():
    store = GuildSettingsStore(":memory:")
    assert store.get_escalation_ladder(1) == DEFAULT_LADDER
    custom = [{"strikes": 1, "action": "warn"},
              {"strikes": 2, "action": "kick"}]
    store.update_settings(1, {"escalation_ladder": custom})
    assert store.get_escalation_ladder(1) == custom
    assert store.get_escalation_ladder(2) == DEFAULT_LADDER
    store.close()


def test_log_toggles():
    store = GuildSettingsStore(":memory:")
    assert store.log_enabled(1, "message_delete") is True
    store.update_settings(1, {"log": {"message_delete": False}})
    assert store.log_enabled(1, "message_delete") is False
    assert store.log_enabled(1, "message_edit") is True
    store.close()


def test_antinuke_config():
    store = GuildSettingsStore(":memory:")
    cfg = store.antinuke_config(1)
    assert cfg["enabled"] is True
    assert cfg["window_seconds"] == 30
    store.update_settings(1, {"antinuke": {"enabled": False}})
    assert store.antinuke_config(1)["enabled"] is False
    assert store.antinuke_config(1)["thresholds"]["ban"] == 3
    store.close()


def test_effective_automod_config_merges_overrides():
    file_config = {"spam": {"enabled": True, "messages": 5, "action": "warn"},
                   "caps": {"enabled": True, "ratio": 0.7}}
    merged = effective_automod_config(file_config, {"spam": {"messages": 3}})
    assert merged["spam"]["messages"] == 3
    assert merged["spam"]["enabled"] is True  # untouched key survives
    assert merged["caps"]["ratio"] == 0.7
    assert effective_automod_config(file_config, {}) == file_config
