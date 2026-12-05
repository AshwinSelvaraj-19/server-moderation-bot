import asyncio
import sys
from .menus import MenuHandler
from .renderer import TerminalRenderer

class TerminalApp:
    def __init__(self, bot):
        self.bot = bot
        self.renderer = TerminalRenderer()
        self.menu_handler = MenuHandler(bot)
        self.running = False
        
    async def main_loop(self):
        self.running = True
        while self.running:
            state = await self.menu_handler.render_current_state()
            
            if state == "exit":
                await self.shutdown()
                break
                
            try:
                user_input = await asyncio.get_event_loop().run_in_executor(
                    None, input
                )
                new_state = await self.menu_handler.process_input(user_input)
                
                if new_state == "exit":
                    await self.shutdown()
                    break
                    
            except (EOFError, KeyboardInterrupt):
                await self.shutdown()
                break
                
    async def shutdown(self):
        self.running = False
        self.renderer.clear_screen()
        print("Shutting down Heaven Moderation System...")
        await self.bot.close()
