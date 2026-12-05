# Changelog

All notable changes to Heaven Moderation System are documented here.

## [2.2.0] — 2026-12-06

More features, more advanced. 17 new slash commands (44 top-level in total), plus a verification gate, tickets, voice moderation, warn decay, anti-ghost-ping, invite tracking, server backup, channel nuke, and reaction roles.

### Added
- **Verification gate** (`bot/cogs/verification.py`): `/verify-setup [channel] [role] [unverified_role]` posts a message with a persistent **Verify** button (no captcha, no external service). Clicking it grants the verified role and removes the unverified role if configured. Config stored per guild in `bot/guild_settings.py`; the button keeps working after restarts.
- **Tickets / modmail** (`bot/tickets.py` + cog): `/ticket [reason]` creates a private text channel under a `Tickets` category (opener + moderators only); `/close [reason]` writes a plain-text transcript of the channel history to the modlog channel as a file attachment, then deletes the channel; `/tickets` lists open tickets. Terminal menus gain an **Open Tickets** view.
- **Voice moderation** (`bot/cogs/moderation.py`): `/vmute`, `/vunmute`, `/vdeafen`, `/vundeafen`, `/disconnect`, `/move <member> <voice channel>` — all reusing the shared hierarchy + permission checks from `bot/checks.py`, all logged to the modlog with a case number.
- **Advanced purge** (`bot/purge_filters.py` + `bot/cogs/purge.py`): `/purge` is now a group — `all` (the old behaviour), `user` (only one member's messages), `links` (only messages with links), `bots` (only bot messages). Pure filter functions, unit-tested.
- **Warn decay** (`bot/warns.py`): warns expire after `warn_decay_days` (per-guild setting, default 90, `0` = never). Decay is applied whenever warnings are read (`/warnings`, `/escalation`, AutoMod strike checks) and by a daily sweep in the background timer loop. The modlog case for a warn is kept even after the warn decays.
- **Anti-ghost-ping** (`bot/ghostping.py` + logging cog): a message with user/role mentions deleted within `ghost_ping_window_seconds` (default 60) posts a ghost-ping alert to the modlog (who pinged whom, content truncated). If `ghost_ping_warn` is on, the pinger also gets a warn on the strike ladder. Pure detection function, unit-tested.
- **Invite tracking** (`bot/invites.py` + cog): the bot caches guild invites on ready and, on every member join, diffs the cache to find which invite was used; the inviter is stored per member in SQLite. `/invites [member]` shows who invited them and the invite leaderboard counts.
- **Server backup & settings import** (`bot/backup.py` + cog): `/backup` exports roles (name, colour, permissions, position), channels (name, type, position, category) and guild settings as a JSON file attachment — never tokens, member data, or message content. `/importsettings` takes an attached JSON file, validates its shape strictly, and applies **only** guild-settings fields (roles/channels in the file are ignored; forbidden keys such as token/password/members are rejected).
- **Channel nuke** (`bot/cogs/moderation.py`): `/nuke` clones the channel it is run in (same name, topic, category, permissions, position) and deletes the original, logging a case. The new channel is created first, then the original is deleted. Requires Manage Channels and a literal `confirm: yes` — refused without it.
- **Reaction roles** (`bot/reaction_roles.py` + cog): `/reactionrole <message_id> <emoji> <role>` binds an emoji (unicode or custom `<:name:id>` / `<a:name:id>`) on a message to a role, `/reactionroles` lists bindings, `/reactionrole-remove` unbinds. `on_raw_reaction_add` / `on_raw_reaction_remove` grant/remove the role. Bindings stored in SQLite per guild.
- **New slash commands** (44 top-level): `/verify-setup`, `/ticket`, `/close`, `/tickets`, `/vmute`, `/vunmute`, `/vdeafen`, `/vundeafen`, `/disconnect`, `/move`, `/nuke`, `/backup`, `/importsettings`, `/invites`, `/reactionrole`, `/reactionroles`, `/reactionrole-remove`, plus the `/purge` group (`all` / `user` / `links` / `bots`).
- **Terminal menus**: **Open Tickets** list (moderation menu item 17), warn-decay note + expired-hidden count in View Warnings, warn decay / ghost-ping / verification lines in the Settings view.
- **Tests**: verification (store + button callback with mocks), tickets (store + transcript builder), voice moderation (mocks), purge filters, warn decay, ghost-ping, invite diff, backup builder + import validator, reaction roles (store + emoji matching) — 148 pytest tests pass (97 in v3).
- **README** rewritten to a professional, advanced standard: Mermaid architecture diagram, feature matrix, "Why Heaven Moderation System" comparison vs hosted bots, grouped command reference (Moderation / Safety / Utility / Setup), full configuration reference (`.env` + per-guild settings), troubleshooting section, updated project structure.

### Changed
- **Breaking: `/purge <amount>` is now `/purge all <amount>`.** `/purge` became a command group with subcommands `all` / `user` / `links` / `bots`; the plain `/purge <amount>` form no longer exists. Use `/purge all <amount>` for the same behaviour as before.
- `/settings` now also shows warn decay, ghost-ping warn/window, and verification status.
- `/help` lists all new commands.
- The background timer loop now also runs the daily warn-decay sweep (24-hour gate, per-guild decay days).
- The logging cog now tracks messages with mentions so ghost pings can be detected on delete.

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
