# Changelog

All notable changes to Heaven Moderation System are documented here.

## [2.1.0] — 2026-12-06

Advanced moderation. The bot is renamed to **Heaven Moderation System** in this release (see Renamed below) — the GitHub repo slug stays `server-moderation-bot`.

### Added
- **Strike escalation ladder** (`bot/warns.py`): warns now climb a ladder instead of a single warn-limit timeout — 1st strike warn only, 2nd timeout 10 min, 3rd timeout 1 hour, 4th kick, 5th ban (further strikes repeat the ban). Configurable per server; `/escalation` shows a member's strikes and the next step.
- **Tempban / softban / quarantine** (`bot/timers.py`, `operations/moderation.py`): `/tempban` with a persisted expiry (auto-unban fires on startup even if the bot was offline), `/softban` (ban + immediate unban, 7 days of messages wiped), `/quarantine` / `/unquarantine` with the member's original roles saved in SQLite and restored exactly.
- **Anti-nuke** (`bot/antinuke.py` + cog): per-actor destructive-event detection (channel deletes/creates, bans, kicks, role deletes, member removals) in a 30s window; on trip it alerts the modlog and locks all text channels. Never bans, never strips roles, never trips on the server owner.
- **Server logging** (`bot/cogs/logging.py`): message deletes/edits, member joins/leaves, nickname changes — all to the modlog channel as embeds, each toggleable per server. Message content is never written to SQLite.
- **Advanced AutoMod detectors** (`bot/automod.py`): scam/phishing domains, URL shorteners, Zalgo text, emoji spam, duplicate messages — all pure functions with tests; new sections in `config/automod.json`.
- **Per-guild settings** (`bot/guild_settings.py` + `/settings`): modlog channel, escalation ladder, anti-nuke thresholds, log toggles, quarantine role, and AutoMod overrides stored in SQLite per server, falling back to `config/automod.json` / `.env` defaults.
- **Case management**: `/case <number>` views one case; `/reason <number> <new reason>` edits its stored reason (Moderate Members only).
- **New slash commands** (27 total): `/tempban`, `/softban`, `/quarantine`, `/unquarantine`, `/escalation`, `/case`, `/reason`, `/settings`.
- **Terminal menus**: Tempban, Quarantine/Unquarantine, View Case, and a Settings view.
- **Tests**: escalation ladder, timers + quarantine role restore (mocks), anti-nuke detector, advanced AutoMod, guild settings, cases — 97 pytest tests pass (45 in v2).

### Changed
- `/warn` and AutoMod warns now apply the strike ladder instead of a fixed 60-minute auto-timeout at `WARN_LIMIT` (the env var remains as a legacy fallback).
- The modlog channel now resolves per guild (guild settings first, `.env` fallback).
- AutoMod rules are now file config + per-guild overrides merged at runtime.
- SQLite database file renamed to `heaven_moderation.db` (see Renamed below).

### Renamed
- PhoenixGuard → **Heaven Moderation System** everywhere user-facing and in code (class `HeavenModerationBot`, logger `HeavenModeration`, database `heaven_moderation.db`). The repo slug, GitHub URLs, the `bot/` package, and the Heaven Society invite link are unchanged. CHANGELOG entries for v1/v2 below still say PhoenixGuard — that was the name at the time.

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
