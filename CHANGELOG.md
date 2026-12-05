# Changelog

All notable changes to PhoenixGuard are documented here.

## [2.0.0] — 2026-12-06

The first full moderation release. Everything below is new in v2.

### Added
- **Slash commands** (`bot/cogs/`): `/ban`, `/kick`, `/timeout`, `/untimeout`, `/unban`, `/warn`, `/warnings`, `/clearwarns`, `/purge`, `/slowmode`, `/lockdown`, `/unlock`, `/nick`, `/role`, `/userinfo`, `/serverinfo`, `/modlog`, `/help`, `/automod` — all with embeds and modlog cases.
- **Shared permission + hierarchy checks** (`bot/checks.py`): one helper used by both the slash commands and the terminal operations, so the rules can never drift apart.
- **Warn system** (`bot/warns.py`): persistent SQLite warns with case numbers; auto-timeout for 60 minutes when a member reaches the warn limit (`WARN_LIMIT`, default 3).
- **AutoMod** (`bot/automod.py` + cog): spam burst detection, Discord invite filter, bad-words list, caps ratio, mass-mention detection, link filter — all configurable in `config/automod.json`.
- **Raid protection** (`bot/raid.py` + AutoMod cog): join-burst detection, new-account age check, modlog alert, optional auto-lockdown.
- **Modlog + audit** (`bot/cases.py`, `bot/modlog.py`): every action writes a case to SQLite and to the configured modlog channel; `/modlog` and the terminal show recent cases.
- **Welcome / goodbye messages** (`bot/cogs/welcome.py`): configurable channel and message in `config/automod.json`.
- **Terminal CLI**: new menus — Warn user, View warnings, Clear warnings, Unban, Purge messages, Slowmode, Lockdown/Unlock, AutoMod status/config view, View modlog, Server information.
- **Config**: `GUILD_ID`, `MODLOG_CHANNEL_ID`, `PREFIX`, `WARN_LIMIT`, `DATA_DIR` in `config/settings.py`; `.env.example` documents every variable.
- **Deployment**: `Dockerfile`, `docker-compose.yml`, `.dockerignore`.
- **Repo hygiene**: MIT `LICENSE`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, issue/PR templates, GitHub Actions CI (`pytest` + `py_compile` on Python 3.12).
- **Tests**: `tests/` — warn store, AutoMod detectors, raid detection, hierarchy checks, config. Original `test_menu_states.py` / `test_phase2.py` still pass.
- **`--check-config` smoke test**: `python main.py --check-config` validates settings without connecting to Discord.

### Changed
- Bot now requests the **Message Content** intent (required for AutoMod message scanning).
- Command prefix is configurable via `PREFIX` (default `!`).
- README rewritten: quick start, full slash-command table, config table, Docker/Render/Railway deploy, FAQ.

## [1.0.0] — 2026-08

The original private release (see `original/` for the preserved v1 source).

- Terminal/CLI-only Discord bot (discord.py).
- Server list + server operation menus.
- Moderation: ban, kick, timeout, remove timeout, mass ban, mass kick — with permission and role-hierarchy checks.
- Server management: create/delete channels.
- Config via `.env` (`DISCORD_BOT_TOKEN`).
