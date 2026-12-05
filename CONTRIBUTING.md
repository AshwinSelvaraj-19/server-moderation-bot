# Contributing to Heaven Moderation System

Thanks for helping make Heaven Moderation System better! Contributions are welcome — bug fixes, new moderation features, docs, and tests.

## How to contribute

1. **Fork** the repo and create a branch: `git checkout -b fix/short-description`
2. **Set up locally:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   cp .env.example .env        # fill in your own bot token
   ```
3. **Make your change.** Keep it focused — one feature or fix per pull request.
4. **Add or update tests** for anything behavioural (see `tests/`). Pure logic
   (detectors, stores, checks) must be testable without a Discord connection.
5. **Run the checks:**
   ```bash
   python -m py_compile $(find . -name "*.py" -not -path "./.venv/*" -not -path "./original/*")
   python -m pytest -q
   python main.py --check-config   # should fail cleanly with no token set
   ```
6. **Open a pull request** using the PR template. Describe what changed and how you tested it.

## Rules

- **Never commit a token or any secret.** `.env` is git-ignored for a reason. Use `.env.example` for new settings.
- **No placeholders.** If a feature isn't finished, don't submit it — finish it or leave it out.
- **Keep the terminal menus and slash commands in sync.** Moderation rules live in `bot/checks.py` — reuse them, don't duplicate them.
- **Respect Discord's rules.** This bot is for moderating servers you own or moderate. Don't use it to spam, raid, or harass.
- **Be kind in reviews and issues.** See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Questions?

Join Heaven Society — https://discord.com/invite/vpEEbcHrHQ — and ask in the server.
