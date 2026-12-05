"""Heaven Moderation System configuration.

All secrets come from environment variables (loaded from ``.env``).
Never put a real token in code or in ``.env.example``.
"""
import os
from pathlib import Path

from dotenv import load_dotenv


class Settings:
    """Load and validate Heaven Moderation System settings from the environment."""

    def __init__(self, env_file: str | Path | None = None):
        load_dotenv(dotenv_path=env_file)
        self.discord_token = os.getenv("DISCORD_BOT_TOKEN")
        # Optional: if set, slash commands sync to this guild instantly
        # (global sync can take up to an hour to propagate).
        guild_id = os.getenv("GUILD_ID", "").strip()
        self.guild_id = int(guild_id) if guild_id.isdigit() else None
        modlog_id = os.getenv("MODLOG_CHANNEL_ID", "").strip()
        self.modlog_channel_id = int(modlog_id) if modlog_id.isdigit() else None
        self.prefix = os.getenv("PREFIX", "!").strip() or "!"
        warn_limit = os.getenv("WARN_LIMIT", "3").strip()
        try:
            self.warn_limit = int(warn_limit)
        except ValueError:
            self.warn_limit = 3
        if self.warn_limit < 1:
            self.warn_limit = 3
        self.data_dir = Path(os.getenv("DATA_DIR", "data")).expanduser()
        self.data_dir.mkdir(parents=True, exist_ok=True)

    @property
    def db_path(self) -> Path:
        """Path to the SQLite database (warns + modlog cases)."""
        return self.data_dir / "heaven_moderation.db"

    @property
    def automod_config_path(self) -> Path:
        return Path(__file__).resolve().parent / "automod.json"

    def validate(self):
        """Raise ValueError if the configuration cannot run the bot."""
        if not self.discord_token:
            raise ValueError("DISCORD_BOT_TOKEN not found in environment variables")
        if self.discord_token == "your_bot_token_here":
            raise ValueError("Please set your actual Discord bot token in .env file")
        return True

    def as_dict(self):
        """Safe summary for --check-config (never includes the token)."""
        return {
            "token_set": bool(self.discord_token),
            "guild_id": self.guild_id,
            "modlog_channel_id": self.modlog_channel_id,
            "prefix": self.prefix,
            "warn_limit": self.warn_limit,
            "data_dir": str(self.data_dir),
            "db_path": str(self.db_path),
        }


settings = Settings()
