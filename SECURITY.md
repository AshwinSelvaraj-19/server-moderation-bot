# Security Policy

## Supported versions

| Version | Supported |
| ------- | --------- |
| 2.x     | ✅ Yes    |
| 1.x     | ❌ No — please upgrade to v2 |

## Reporting a vulnerability

**Do not open a public issue for a security problem.**

Instead, report it privately — open a draft issue with only the words "security report" and no details, or ask in the Heaven Society server (https://discord.com/invite/vpEEbcHrHQ) for a private contact, and share the details there. Include:

- What the problem is and where it is
- Steps to reproduce it (if safe to share)
- What you think the impact is

We will confirm the report, fix it, and credit you in the release notes if you want.

## What we already do

- The bot token is only ever read from the environment / `.env` — never hard-coded, never logged.
- `.env` and the `data/` database are git-ignored.
- Moderation actions always check the bot's permissions and the role hierarchy before acting.

## What you should do

- Never share your bot token. If it leaks, reset it immediately in the [Discord Developer Portal](https://discord.com/developers/applications).
- Keep your `.env` file out of git, screenshots, and pastes.
