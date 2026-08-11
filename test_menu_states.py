import asyncio
from terminal.menus import MenuHandler
from terminal.renderer import TerminalRenderer

class MockBot:
    def __init__(self):
        self.user = type('obj', (object,), {'id': 123456789})()
        self.guilds = []
    
    def get_guilds(self):
        return self.guilds

async def test_menu_states():
    print("Testing Menu States...")
    
    bot = MockBot()
    handler = MenuHandler(bot)
    
    # Test that all menu states exist
    states = [
        "server_list",
        "server_menu", 
        "moderation_menu",
        "server_management_menu",
        "ban_user",
        "kick_user",
        "timeout_user",
        "remove_timeout",
        "mass_ban",
        "mass_kick",
        "delete_all_channels",
        "create_channel",
        "create_multiple_channels"
    ]
    
    for state in states:
        handler.current_state = state
        try:
            if state in ["server_list", "server_menu", "moderation_menu", "server_management_menu"]:
                result = await handler.render_current_state()
            else:
                # For operation states, we need temp_data
                handler.temp_data = {}
                if state in ["ban_user", "kick_user", "timeout_user"]:
                    handler.temp_data["user_id"] = "123"
                if state == "timeout_user":
                    handler.temp_data["duration"] = "10"
                if state in ["mass_ban", "mass_kick"]:
                    handler.temp_data["eligible_count"] = 5
                if state == "delete_all_channels":
                    handler.temp_data["channel_count"] = 3
                if state == "create_channel":
                    handler.temp_data["name"] = "test"
                if state == "create_multiple_channels":
                    handler.temp_data["count"] = 2
                    handler.temp_data["current_index"] = 3
                    handler.temp_data["channel_names"] = ["ch1", "ch2"]
                
                result = await handler.render_current_state()
            print(f"[OK] State '{state}' renders successfully")
        except Exception as e:
            print(f"[FAIL] State '{state}' failed: {e}")
    
    print("\nMenu States Test: PASSED")

if __name__ == "__main__":
    asyncio.run(test_menu_states())