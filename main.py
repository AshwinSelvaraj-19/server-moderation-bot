import asyncio
import sys
import io
from bot.client import PhoenixGuardBot
from terminal.app import TerminalApp
from terminal.renderer import TerminalRenderer
from config.settings import settings

# Set UTF-8 encoding for stdout to handle special characters
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

async def main():
    renderer = TerminalRenderer()
    
    try:
        settings.validate()
    except ValueError as e:
        print(f"[!] Configuration Error: {e}")
        print("\nPlease:")
        print("1. Copy .env.example to .env")
        print("2. Add your Discord bot token to .env")
        sys.exit(1)
    except Exception as e:
        print(f"[!] Error loading configuration: {e}")
        sys.exit(1)
    
    renderer.print_startup_status()
    renderer.print_success("Loading configuration")
    renderer.print_success("Connecting to Discord...")
    
    bot = PhoenixGuardBot(settings.discord_token)
    app = TerminalApp(bot)
    
    try:
        # Start the bot in a background task
        bot_task = asyncio.create_task(bot.start(settings.discord_token))
        
        # Wait for bot to be ready
        await bot.wait_until_ready()
        
        renderer.print_success("Discord connection established")
        renderer.print_success(f"Loaded {bot.get_guild_count()} servers")
        
        await app.main_loop()
        
        # Cancel bot task when app exits
        bot_task.cancel()
        try:
            await bot_task
        except asyncio.CancelledError:
            pass
            
    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Shutting down...")
        await bot.close()
    except Exception as e:
        print(f"\n[!] Fatal error: {e}")
        await bot.close()
        sys.exit(1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Shutting down...")
        sys.exit(0)
