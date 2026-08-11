import os
from dotenv import load_dotenv
from pathlib import Path

class Settings:
    def __init__(self):
        load_dotenv()
        self.discord_token = os.getenv('DISCORD_BOT_TOKEN')
        
    def validate(self):
        if not self.discord_token:
            raise ValueError("DISCORD_BOT_TOKEN not found in environment variables")
        if self.discord_token == "your_bot_token_here":
            raise ValueError("Please set your actual Discord bot token in .env file")
        return True

settings = Settings()
