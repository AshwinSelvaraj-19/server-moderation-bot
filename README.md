# 🛡️ Heaven Moderation System

> **Free open-source Discord moderation bot — ban, kick, timeout, warns, AutoMod, raid protection, modlog and more.**

[![GitHub stars](https://img.shields.io/github/stars/AshwinSelvaraj-19/server-moderation-bot?style=social)](https://github.com/AshwinSelvaraj-19/server-moderation-bot/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/AshwinSelvaraj-19/server-moderation-bot?style=social)](https://github.com/AshwinSelvaraj-19/server-moderation-bot/network/members)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/AshwinSelvaraj-19/server-moderation-bot/blob/main/LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![discord.py](https://img.shields.io/badge/discord.py-2.3%2B-blueviolet.svg)](https://discordpy.readthedocs.io/)
[![Last commit](https://img.shields.io/github/last-commit/AshwinSelvaraj-19/server-moderation-bot)](https://github.com/AshwinSelvaraj-19/server-moderation-bot/commits/main)

## ⭐ Star this repo

**If this bot helps your server, please star this repo — it helps more people find it.** Starring is free, takes one second, and is the best way to support Heaven Moderation System. If you use it, consider sharing it with another server owner too.

## Table of contents

- [Features](#features)
- [Quick start — up and running in 5 minutes](#quick-start--up-and-running-in-5-minutes)
- [Slash commands](#slash-commands)
- [Terminal mode](#terminal-mode)
- [Warn system & strike escalation](#warn-system--strike-escalation)
- [Tempban, softban & quarantine](#tempban-softban--quarantine)
- [Anti-nuke](#anti-nuke)
- [Server logging](#server-logging)
- [Per-guild settings](#per-guild-settings)
- [AutoMod & raid protection](#automod--raid-protection)
- [Modlog](#modlog)
- [Welcome & goodbye messages](#welcome--goodbye-messages)
- [Configuration](#configuration)
- [Deploy](#deploy)
- [Project structure](#project-structure)
- [FAQ](#faq)
- [Contributing](#contributing)
- [License](#license)
- [Support / Contact](#support--contact)

## Features

| Feature | What it does |
| ------- | ------------ |
| **Slash commands** | 27 commands: ban, kick, timeout, tempban, softban, quarantine, warn, purge, slowmode, lockdown, cases, settings and more |
| **Strike escalation** | Warns climb a ladder: 1st warn, 2nd timeout 10 min, 3rd timeout 1 h, 4th kick, 5th ban — configurable per server |
| **Tempban / softban / quarantine** | Temporary bans with auto-unban, softbans that wipe messages, quarantine that strips and restores roles |
| **Anti-nuke** | Detects mass channel deletes, bans, kicks and role deletes, then alerts and locks the server down |
| **Server logging** | Message deletes/edits, joins, leaves and nickname changes, all to the modlog channel |
| **Per-guild settings** | Modlog channel, escalation ladder, anti-nuke thresholds and log toggles, set per server |
| **Warn system** | Persistent warns in SQLite, with the strike escalation ladder |
| **AutoMod** | Spam bursts, invite links, bad words, caps spam, mass mentions, link filter, scam domains, URL shorteners, Zalgo, emoji spam, duplicate messages |
| **Raid protection** | Join-burst detection, new-account age check, modlog alert, optional auto-lockdown |
| **Modlog** | Every action saved to SQLite *and* posted to your modlog channel, with case numbers |
| **Terminal mode** | Run the same moderation actions from a terminal menu — no Discord commands needed |
| **Welcome messages** | Configurable join / leave messages |
| **Safe by design** | Every action checks the bot's permissions and the role hierarchy first |
| **Easy deploy** | Runs anywhere Python runs — plus Docker, Render, and Railway |
| **Free & open source** | MIT licensed. No paywall, no premium tier, no data collection |

## Quick start — up and running in 5 minutes

### 1. Create the bot in the Discord Developer Portal

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**. Name it `Heaven Moderation System` (or anything you like).
2. Go to **Bot** → **Add Bot** → **Reset Token** and copy the token. **Keep it secret — never share it or commit it to git.**
3. On the same **Bot** page, enable these **Privileged Gateway Intents**:
   - ✅ **Server Members Intent** (needed to see members and check roles)
   - ✅ **Message Content Intent** (needed for AutoMod message scanning)
4. Go to **OAuth2 → URL Generator**, tick the `bot` scope and these permissions: **Ban Members, Kick Members, Moderate Members, Manage Messages, Manage Channels, Manage Nicknames, Manage Roles, Read Message History, Send Messages, Embed Links**. Copy the generated URL, open it, pick your server, and authorise.
5. **Important:** drag the Heaven Moderation System role **above** the roles of members it should moderate in **Server Settings → Roles**. Discord blocks the bot from moderating anyone with a role equal to or above its own.

### 2. Install Heaven Moderation System

```bash
git clone https://github.com/AshwinSelvaraj-19/server-moderation-bot.git
cd server-moderation-bot
pip install -r requirements.txt
cp .env.example .env
```

### 3. Configure

Edit `.env` and paste your token:

```env
DISCORD_BOT_TOKEN=your_actual_bot_token_here
```

Optional: set `GUILD_ID` to your server ID to make slash commands appear instantly (otherwise global sync can take up to an hour), and `MODLOG_CHANNEL_ID` to a channel where moderation actions are logged. See [Configuration](#configuration).

### 4. Check your config (no Discord connection needed)

```bash
python main.py --check-config
```

### 5. Run it

```bash
python main.py
```

The bot connects, syncs its slash commands, and opens the terminal menu. In Discord, type `/` to see all Heaven Moderation System commands.

## Slash commands

All moderation commands check two things before acting: the **bot's permissions** and the **role hierarchy** (the bot can't moderate the server owner, itself, or anyone with a role equal to or above its own — and moderators can't act on members above their own role either). Every action is logged to the modlog with a case number.

| Command | What it does | Who can use it |
| ------- | ------------ | -------------- |
| `/ban <member> [reason] [delete_days]` | Ban a member, optionally deleting up to 7 days of messages | Ban Members |
| `/kick <member> [reason]` | Kick a member | Kick Members |
| `/timeout <member> [minutes] [reason]` | Timeout a member (1–40320 min) | Moderate Members |
| `/untimeout <member>` | Remove a member's timeout | Moderate Members |
| `/unban <user_id> [reason]` | Unban a user by ID | Ban Members |
| `/warn <member> [reason]` | Warn a member (strike escalation ladder applies) | Moderate Members |
| `/warnings <member>` | Show a member's warnings | Moderate Members |
| `/clearwarns <member>` | Clear all warnings for a member | Moderate Members |
| `/escalation <member>` | Show a member's strikes and the next escalation step | Moderate Members |
| `/tempban <member> <minutes> [reason]` | Ban for a set time, auto-unban when it expires | Ban Members |
| `/softban <member> [reason]` | Ban + immediate unban, wipes 7 days of messages | Ban Members |
| `/quarantine <member> [reason]` | Strip a member's roles, give them the Quarantined role | Manage Roles |
| `/unquarantine <member>` | Restore a quarantined member's original roles | Manage Roles |
| `/case <number>` | View one moderation case | Moderate Members |
| `/reason <number> <new reason>` | Edit the stored reason of a case | Moderate Members |
| `/settings` | Show this server's settings (ladder, anti-nuke, logging) | Manage Server |
| `/purge <amount>` | Bulk-delete 1–100 recent messages | Manage Messages |
| `/slowmode <seconds>` | Set slowmode delay (0 = off, max 21600) | Manage Channels |
| `/lockdown` | Lock the current channel (nobody can send messages) | Manage Channels |
| `/unlock` | Unlock the current channel | Manage Channels |
| `/nick <member> [nickname]` | Change a member's nickname (empty = reset) | Manage Nicknames |
| `/role <member> <role> <add\|remove>` | Add or remove a role | Manage Roles |
| `/userinfo [member]` | Details about a member | Everyone |
| `/serverinfo` | Details about this server | Everyone |
| `/modlog [limit]` | Show recent moderation cases | Moderate Members |
| `/automod` | Show AutoMod + raid protection status | Manage Server |
| `/help` | Show all commands | Everyone |

## Terminal mode

Don't want to use Discord commands? Run `python main.py` and use the terminal menus instead — the same actions, from your keyboard:

```
[1] Moderation          → Ban, Kick, Timeout, Mass Ban/Kick, Warn,
                          View Warnings, Unban, Purge, Slowmode,
                          Lockdown/Unlock, View Modlog, Tempban,
                          Quarantine / Unquarantine, View Case
[2] Server Management   → Create / delete channels
[3] AutoMod Status      → View current AutoMod + raid rules
[4] Warnings            → Warn user, view warnings, clear warnings
[5] Server Information  → Members, channels, roles, owner
[6] Settings            → Per-guild settings (ladder, anti-nuke, logging)
```

Use `B` to go back and `0` to exit. Destructive actions (mass ban, mass kick, delete all channels) ask for a typed confirmation first.

## Warn system & strike escalation

- `/warn` records a warn with a case number, the moderator, the reason, and a timestamp — stored in SQLite (`data/heaven_moderation.db`), so warns survive restarts.
- `/warnings` lists a member's warns; `/clearwarns` removes them all.
- `/escalation` shows a member's strike count and what the next strike will do.
- **Strike ladder (default):** 1st strike → warn only · 2nd → timeout 10 minutes · 3rd → timeout 1 hour · 4th → kick · 5th → ban. Further strikes repeat the last step. The ladder is stored per server (see [Per-guild settings](#per-guild-settings)) — the old `WARN_LIMIT` env var is only a legacy fallback.

## Tempban, softban & quarantine

- `/tempban <member> <minutes>` bans a member for a set time. The expiry is saved in SQLite, so if the bot restarts, the unban still happens — due tempbans are processed on startup and every minute after that.
- `/softban` bans and immediately unbans a member, wiping up to 7 days of their messages — a clean kick that also clears their history.
- `/quarantine` strips a member's roles (saved in SQLite) and gives them a `Quarantined` role that can't send messages or join voice. `/unquarantine` removes that role and restores their original roles exactly. The quarantine role is created automatically the first time you use it.

## Anti-nuke

Heaven Moderation System watches for destructive bursts by a single actor inside a 30-second window (defaults): 3 channel deletes, 3 channel creates, 3 bans, 3 kicks, 3 role deletes, or 5 member removals. When a threshold trips, it:

1. Posts an alert to the modlog channel naming the actor and the counts.
2. Locks down every text channel in the server.

It **never** bans anyone and **never** strips roles automatically, and it can never trip on the server owner or on the bot's own actions. Thresholds and the window are configurable per server (see [Per-guild settings](#per-guild-settings)).

## Server logging

Joins, leaves, message deletes/edits, and nickname changes are logged to the modlog channel as embeds:

| Event | What is logged |
| ----- | -------------- |
| Message deleted | Author, channel, content (truncated to 1000 chars), attachment count |
| Message edited | Author, channel, before and after text |
| Member joined | Account age, member count |
| Member left | Account age, how long they were a member |
| Nickname changed | Before and after nickname |

Each event type can be toggled per server. Message content is logged to Discord only — it is never written to SQLite.

## Per-guild settings

`/settings` (Manage Server) shows the current setup for your server. Settings are stored in SQLite and override the `config/automod.json` and `.env` defaults:

- **Modlog channel** — where modlog embeds and server logs go (falls back to `MODLOG_CHANNEL_ID`).
- **Escalation ladder** — your own strike ladder for this server.
- **Anti-nuke** — enabled/disabled, window, and per-event thresholds.
- **Logging toggles** — which events are logged.
- **Quarantine role** — the role used by `/quarantine` (created automatically on first use).
- **AutoMod overrides** — per-server tweaks to the `config/automod.json` rules.

## AutoMod & raid protection

Edit `config/automod.json` and restart the bot. No code changes needed.

| Rule | Default | What it catches |
| ---- | ------- | --------------- |
| `spam` | 5 msgs / 5 s → warn | Message bursts (flooding) |
| `invite_filter` | on → delete | Discord invite links (`discord.gg/...`) |
| `bad_words` | on → delete, empty list | Words you add to the `words` list |
| `caps` | on → delete | Messages ≥ 10 chars that are ≥ 70% caps |
| `mass_mention` | on → warn | More than 5 user/role pings in one message |
| `link_filter` | off → delete | Any URL (enable it if you want a links-off server) |
| `scam_domains` | on → delete | Known phishing / "free Nitro" domains (edit the list in the config) |
| `url_shorteners` | on → delete | Shortened links (bit.ly, tinyurl, t.co, …) |
| `zalgo` | on → delete | Text drowned in combining characters (Zalgo) |
| `emoji_spam` | on → delete | More than 10 custom emoji, or a message that is over 50% emoji |
| `duplicate` | on → warn | Same message 3 times in 10 seconds |
| `raid` | on | 5+ joins in 30 s from accounts younger than 7 days → modlog alert; `auto_lockdown` (off by default) locks all text channels |

Per-server AutoMod overrides live in the guild settings store (see [Per-guild settings](#per-guild-settings)) — the file rules are the defaults every server starts from.

Example — add bad words and turn on the link filter:

```json
{
  "bad_words": { "enabled": true, "words": ["spamword", "badlink"], "action": "delete" },
  "link_filter": { "enabled": true, "action": "delete" }
}
```

Check the live status anytime with `/automod` in Discord or menu `[3]` in the terminal.

## Modlog

Every moderation action — slash command, terminal action, or AutoMod action — creates a numbered case:

1. **SQLite:** saved in `data/heaven_moderation.db` (table `cases`).
2. **Discord:** posted as an embed to the channel in `MODLOG_CHANNEL_ID` (if set).

View recent cases with `/modlog` in Discord or **Moderation → View Modlog** in the terminal. `/case <number>` shows one case in full, and `/reason <number> <new reason>` corrects a case's stored reason (Moderate Members only).

## Welcome & goodbye messages

In `config/automod.json`, under `"welcome"`:

```json
{
  "welcome": {
    "enabled": true,
    "channel_id": 123456789012345678,
    "message": "Welcome to {server}, {user}! 🎉",
    "goodbye_message": "{user} has left {server}."
  }
}
```

- `channel_id`: `null` uses the server's system channel.
- Placeholders: `{user}`, `{server}`, `{count}` (member count).

## Configuration

All settings live in `.env` (copy `.env.example` to start). Never commit `.env`.

| Variable | Required | Default | What it does |
| -------- | -------- | ------- | ------------ |
| `DISCORD_BOT_TOKEN` | ✅ Yes | — | Bot token from the Developer Portal |
| `GUILD_ID` | No | — | Sync slash commands to one guild instantly |
| `MODLOG_CHANNEL_ID` | No | — | Channel for modlog embeds |
| `PREFIX` | No | `!` | Prefix for legacy text commands |
| `WARN_LIMIT` | No | `3` | Legacy fallback only — the strike escalation ladder (default: 5 strikes to ban) now decides what a warn does |
| `DATA_DIR` | No | `data` | Folder for the SQLite database |

Check your setup without connecting to Discord:

```bash
python main.py --check-config
```

## Deploy

### Docker

```bash
cp .env.example .env   # fill in your token
docker compose up -d --build
```

Warns and modlog cases persist in `./data` on the host. Edit `config/automod.json` on the host and restart the container (`docker compose restart`) to apply rule changes.

### Render / Railway

1. Push the repo (or your fork) to GitHub.
2. Create a new **Background Worker** (Render) or **Service** (Railway) from the repo.
3. Set the start command to `python main.py`.
4. Add the environment variable `DISCORD_BOT_TOKEN` (and any optional ones) in the dashboard — **never commit your token**.
5. Deploy. The bot runs as a worker (no web port needed).

## Project structure

```
server-moderation-bot/
├── main.py                    # Entry point (--check-config, --help)
├── requirements.txt
├── Dockerfile / docker-compose.yml
├── config/
│   ├── settings.py            # Env-based config (token, guild, warn limit…)
│   └── automod.json           # AutoMod + raid + welcome rules
├── bot/
│   ├── client.py              # discord.py bot, loads cogs, syncs commands, timer loop
│   ├── checks.py              # Shared permission + hierarchy checks
│   ├── warns.py               # SQLite warn store + strike escalation ladder
│   ├── cases.py               # SQLite modlog case store (read/update)
│   ├── timers.py              # Tempban timers + quarantine role storage
│   ├── guild_settings.py      # Per-guild settings store (SQLite)
│   ├── antinuke.py            # Anti-nuke detector (pure functions)
│   ├── automod.py             # AutoMod detectors (pure functions)
│   ├── raid.py                # Raid detection (pure functions)
│   ├── embeds.py              # Embed helpers
│   ├── modlog.py              # Log a case to SQLite + modlog channel
│   └── cogs/
│       ├── moderation.py      # /ban /kick /timeout /tempban /quarantine /warn /case …
│       ├── automod_cog.py     # AutoMod + raid listeners, /automod
│       ├── antinuke_cog.py    # Anti-nuke listeners (alert + lockdown only)
│       ├── logging.py         # Message delete/edit, join/leave, nick logs
│       ├── settings.py        # /settings — per-guild settings view
│       ├── info.py            # /userinfo /serverinfo /help
│       └── welcome.py         # Welcome / goodbye messages
├── operations/
│   ├── moderation.py          # Terminal ban/kick/timeout/mass/unban/tempban/quarantine
│   └── server_management.py   # Terminal channels, purge, slowmode, lockdown
├── terminal/
│   ├── app.py / menus.py / renderer.py   # Terminal UI
├── tests/                     # pytest — warns, escalation, timers, antinuke,
│                              #   advanced automod, guild settings, cases, config
├── test_menu_states.py / test_phase2.py  # Original v1 menu tests
└── .github/workflows/ci.yml   # pytest + py_compile on Python 3.12
```

## FAQ

**Is Heaven Moderation System really free?**
Yes. It's MIT licensed — free to use, modify, and self-host, with no premium tier and no data collection. The only cost is wherever you run it (your own PC is free).

**Do I need to know how to code?**
No. Follow the 5-minute quick start: create the bot, paste the token into `.env`, run `python main.py`. The terminal menus and slash commands do the rest.

**Why don't the slash commands show up?**
Global command sync can take up to an hour. For instant sync, set `GUILD_ID` to your server ID in `.env` and restart. Also check the bot is actually in the server and has the `bot` scope.

**Why can't the bot ban/kick/timeout someone?**
Discord blocks it when the target's role is equal to or above the bot's highest role. Drag the Heaven Moderation System role above the roles it should moderate in **Server Settings → Roles**. The bot also can't moderate the server owner or itself.

**Why isn't AutoMod deleting messages?**
Check three things: the **Message Content Intent** is enabled in the Developer Portal, the rule is `enabled` in `config/automod.json`, and the bot has **Manage Messages** permission in that channel. Restart the bot after editing the config.

**Where are warns and modlog cases stored?**
In SQLite at `data/heaven_moderation.db` (see `DATA_DIR`). They survive restarts. The file is git-ignored, so your moderation history never ends up in the repo.

**Can I run it 24/7?**
Yes — use Docker (`docker compose up -d`) or a free-tier worker on Render/Railway. Your own PC works too, but the bot stops when the PC sleeps or shuts down.

**Does it work on more than one server?**
Yes. Add the bot to any server with the invite URL. Warns, cases, timers, and settings are per-server (stored per guild ID; `automod.json` rules are the defaults every server starts from, with per-server overrides).

**What happens to a tempban if the bot restarts?**
Nothing is lost — the expiry is in SQLite. On startup the bot processes any tempbans that expired while it was offline and unbans those members.

**Can anti-nuke ban the server owner or a moderator by mistake?**
No. It can never trip on the server owner, and it never bans anyone or strips roles at all — it only alerts the modlog and locks text channels. A moderator then reviews the alert and unlocks the channels with `/unlock`.

**How do I change the strike ladder for my server?**
The default ladder (warn → 10-min timeout → 1-hour timeout → kick → ban) is built in. Per-server ladder editing is stored in the guild settings — see `/settings` for the current ladder for your server.

**I found a bug / I want a feature. What do I do?**
Open an issue using the bug-report or feature-request template. Pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## Contributing

Contributions are welcome! Bug fixes, new moderation features, docs, and tests — see [CONTRIBUTING.md](CONTRIBUTING.md) for the setup and rules. Please run `python -m pytest -q` before opening a pull request.

## License

MIT — see [LICENSE](LICENSE). Copyright © 2026 Ashwin Selvaraj.

---

## Keywords

Heaven Moderation System is a free, open-source discord moderation bot built with discord.py — a discord bot for server moderation with automod, warn system, anti-raid protection, modlog, purge, slowmode, lockdown, and welcome messages. If you are looking for a discord automod bot, a free discord bot to moderate your server, an anti-raid bot, or a simple discord.py bot you can self-host and customise, Heaven Moderation System covers it: server moderation, member management, and automatic spam and invite filtering in one small codebase.

## 💬 Support / Contact

**Need help? Join Heaven Society — https://discord.com/invite/vpEEbcHrHQ — ask in the server and the team will help.**

Found a bug? Open an issue on GitHub. Want a feature? Open a feature request or a pull request.

---

⭐ **If this bot helps your server, please star this repo — it helps more people find it.**
💬 **Questions or help? Join Heaven Society: https://discord.com/invite/vpEEbcHrHQ**
