import asyncio
from .renderer import TerminalRenderer
from operations.moderation import ModerationOperations
from operations.server_management import ServerManagementOperations
from bot import automod as automod_module


def _load_automod_config(bot):
    """Load automod.json (via bot settings path when available)."""
    path = getattr(getattr(bot, "settings", None), "automod_config_path", None)
    return automod_module.load_config(path)

class MenuHandler:
    def __init__(self, bot):
        self.bot = bot
        self.renderer = TerminalRenderer()
        self.current_state = "server_list"
        self.selected_guild = None
        self.moderation_ops = None
        self.server_ops = None
        self.temp_data = {}  # For storing temporary data during multi-step operations
        
    def show_server_list(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_status("ONLINE", self.bot.get_guild_count())
        self.renderer.print_section_title("SELECT SERVER")
        
        guilds = self.bot.get_guilds()
        if not guilds:
            self.renderer.print_error("No servers available. Make sure the bot is added to at least one server.")
            return "exit"
            
        self.renderer.print_server_list(guilds)
        self.renderer.print_prompt()
        
        return "server_list"
        
    def show_server_menu(self, guild):
        self.renderer.clear_screen()
        self.renderer.print_server_header(guild.name.upper())
        self.renderer.print_server_info(
            guild.member_count,
            len(guild.channels),
            len(guild.roles)
        )
        self.renderer.print_section_title("OPERATIONS")
        self.renderer.print_operations_menu()
        self.renderer.print_prompt()
        
        return "server_menu"
        
    def handle_server_list_input(self, user_input):
        guilds = self.bot.get_guilds()
        
        if user_input.lower() == 'b':
            return "exit"
            
        if user_input == '0':
            return "exit"
            
        try:
            selection = int(user_input)
            if 1 <= selection <= len(guilds):
                self.selected_guild = guilds[selection - 1]
                return "server_menu"
            else:
                self.renderer.print_error("Invalid selection.")
                self.renderer.print_info("Please enter a valid option.")
                return "server_list"
        except ValueError:
            self.renderer.print_error("Invalid selection.")
            self.renderer.print_info("Please enter a valid option.")
            return "server_list"
            
    def handle_server_menu_input(self, user_input):
        if user_input.lower() == 'b':
            self.selected_guild = None
            return "server_list"
            
        if user_input == '0':
            return "exit"
            
        try:
            selection = int(user_input)
            if selection == 1:
                # Moderation
                self.moderation_ops = ModerationOperations(self.bot, self.selected_guild)
                self.moderation_ops.set_renderer(self.renderer)
                return "moderation_menu"
            elif selection == 2:
                # Server Management
                self.server_ops = ServerManagementOperations(self.bot, self.selected_guild)
                self.server_ops.set_renderer(self.renderer)
                return "server_management_menu"
            elif selection == 3:
                # AutoMod status / config view
                return "automod_menu"
            elif selection == 4:
                # Warns
                self.moderation_ops = ModerationOperations(self.bot, self.selected_guild)
                self.moderation_ops.set_renderer(self.renderer)
                return "warnings_menu"
            elif selection == 5:
                # Server Information
                return "server_info"
            elif selection == 6:
                # Per-guild settings
                return "settings_menu"
            else:
                self.renderer.print_error("Invalid selection.")
                self.renderer.print_info("Please enter a valid option.")
                return "server_menu"
        except ValueError:
            self.renderer.print_error("Invalid selection.")
            self.renderer.print_info("Please enter a valid option.")
            return "server_menu"
            
    async def process_input(self, user_input):
        if self.current_state == "server_list":
            new_state = self.handle_server_list_input(user_input)
        elif self.current_state == "server_menu":
            new_state = self.handle_server_menu_input(user_input)
        elif self.current_state == "moderation_menu":
            new_state = await self.handle_moderation_menu_input(user_input)
        elif self.current_state == "server_management_menu":
            new_state = await self.handle_server_management_menu_input(user_input)
        elif self.current_state == "ban_user":
            new_state = await self.handle_ban_user_input(user_input)
        elif self.current_state == "kick_user":
            new_state = await self.handle_kick_user_input(user_input)
        elif self.current_state == "timeout_user":
            new_state = await self.handle_timeout_user_input(user_input)
        elif self.current_state == "remove_timeout":
            new_state = await self.handle_remove_timeout_input(user_input)
        elif self.current_state == "mass_ban":
            new_state = await self.handle_mass_ban_input(user_input)
        elif self.current_state == "mass_kick":
            new_state = await self.handle_mass_kick_input(user_input)
        elif self.current_state == "delete_all_channels":
            new_state = await self.handle_delete_all_channels_input(user_input)
        elif self.current_state == "create_channel":
            new_state = await self.handle_create_channel_input(user_input)
        elif self.current_state == "create_multiple_channels":
            new_state = await self.handle_create_multiple_channels_input(user_input)
        elif self.current_state == "warn_user":
            new_state = await self.handle_warn_user_input(user_input)
        elif self.current_state == "view_warnings":
            new_state = await self.handle_view_warnings_input(user_input)
        elif self.current_state == "warnings_menu":
            new_state = await self.handle_warnings_menu_input(user_input)
        elif self.current_state == "clear_warnings":
            new_state = await self.handle_clear_warnings_input(user_input)
        elif self.current_state == "unban_user":
            new_state = await self.handle_unban_user_input(user_input)
        elif self.current_state == "purge_messages":
            new_state = await self.handle_purge_messages_input(user_input)
        elif self.current_state == "slowmode":
            new_state = await self.handle_slowmode_input(user_input)
        elif self.current_state == "lockdown_menu":
            new_state = await self.handle_lockdown_menu_input(user_input)
        elif self.current_state == "automod_menu":
            new_state = await self.handle_automod_menu_input(user_input)
        elif self.current_state == "view_modlog":
            new_state = await self.handle_view_modlog_input(user_input)
        elif self.current_state == "tempban_user":
            new_state = await self.handle_tempban_user_input(user_input)
        elif self.current_state == "quarantine_menu":
            new_state = await self.handle_quarantine_menu_input(user_input)
        elif self.current_state == "view_case":
            new_state = await self.handle_view_case_input(user_input)
        elif self.current_state == "settings_menu":
            new_state = await self.handle_settings_menu_input(user_input)
        elif self.current_state == "tickets_menu":
            new_state = await self.handle_tickets_menu_input(user_input)
        elif self.current_state == "server_info":
            new_state = await self.handle_server_info_input(user_input)
        else:
            new_state = "exit"
            
        self.current_state = new_state
        return new_state
        
    async def render_current_state(self):
        if self.current_state == "server_list":
            return self.show_server_list()
        elif self.current_state == "server_menu":
            return self.show_server_menu(self.selected_guild)
        elif self.current_state == "moderation_menu":
            return await self.show_moderation_menu()
        elif self.current_state == "server_management_menu":
            return await self.show_server_management_menu()
        elif self.current_state == "ban_user":
            return await self.show_ban_user()
        elif self.current_state == "kick_user":
            return await self.show_kick_user()
        elif self.current_state == "timeout_user":
            return await self.show_timeout_user()
        elif self.current_state == "remove_timeout":
            return await self.show_remove_timeout()
        elif self.current_state == "mass_ban":
            return await self.show_mass_ban()
        elif self.current_state == "mass_kick":
            return await self.show_mass_kick()
        elif self.current_state == "delete_all_channels":
            return await self.show_delete_all_channels()
        elif self.current_state == "create_channel":
            return self.show_create_channel()
        elif self.current_state == "create_multiple_channels":
            return self.show_create_multiple_channels()
        elif self.current_state == "warn_user":
            return await self.show_warn_user()
        elif self.current_state == "view_warnings":
            return await self.show_view_warnings()
        elif self.current_state == "warnings_menu":
            return self.show_warnings_menu()
        elif self.current_state == "clear_warnings":
            return await self.show_clear_warnings()
        elif self.current_state == "unban_user":
            return await self.show_unban_user()
        elif self.current_state == "purge_messages":
            return await self.show_purge_messages()
        elif self.current_state == "slowmode":
            return await self.show_slowmode()
        elif self.current_state == "lockdown_menu":
            return await self.show_lockdown_menu()
        elif self.current_state == "automod_menu":
            return self.show_automod_menu()
        elif self.current_state == "view_modlog":
            return self.show_view_modlog()
        elif self.current_state == "tempban_user":
            return await self.show_tempban_user()
        elif self.current_state == "quarantine_menu":
            return await self.show_quarantine_menu()
        elif self.current_state == "view_case":
            return await self.show_view_case()
        elif self.current_state == "settings_menu":
            return self.show_settings_menu()
        elif self.current_state == "tickets_menu":
            return self.show_tickets_menu()
        elif self.current_state == "server_info":
            return self.show_server_info()
        else:
            return "exit"
    
    async def show_moderation_menu(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("MODERATION")
        
        print("[1] Ban User")
        print("[2] Kick User")
        print("[3] Timeout User")
        print("[4] Remove Timeout")
        print("[5] Mass Ban Members")
        print("[6] Mass Kick Members")
        print("[7] Warn User")
        print("[8] View Warnings")
        print("[9] Unban User")
        print("[10] Purge Messages")
        print("[11] Slowmode")
        print("[12] Lockdown / Unlock Channel")
        print("[13] View Modlog")
        print("[14] Tempban User")
        print("[15] Quarantine / Unquarantine")
        print("[16] View Case")
        print("[17] Open Tickets")
        print()
        print("[B] Back")
        print("[0] Exit\n")
        self.renderer.print_prompt()

        return "moderation_menu"
    
    async def show_server_management_menu(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("SERVER MANAGEMENT")
        
        print("[1] Delete All Channels")
        print("[2] Create Channel")
        print("[3] Create Multiple Channels")
        print()
        print("[B] Back")
        print("[0] Exit\n")
        self.renderer.print_prompt()
        
        return "server_management_menu"
    
    async def show_ban_user(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("BAN USER")
        
        if "user_id" not in self.temp_data:
            print("Enter User ID >")
            self.renderer.print_prompt()
            return "ban_user"
        
        if "awaiting_confirmation" in self.temp_data:
            # Show confirmation prompt
            try:
                member = await self.selected_guild.fetch_member(self.temp_data["user_id"])
                print(f"Username: {member.name}")
                print(f"ID: {member.id}")
                print(f"Reason: {self.temp_data['reason']}")
                print("\nConfirm ban? [Y/N]")
                self.renderer.print_prompt()
            except:
                self.renderer.print_error("Member not found.")
                self.temp_data.clear()
            return "ban_user"
        
        # Display user info
        user_id = self.temp_data["user_id"]
        print(f"User ID: {user_id}")
        print("\nReason >")
        self.renderer.print_prompt()
        
        return "ban_user"
    
    async def show_kick_user(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("KICK USER")
        
        if "user_id" not in self.temp_data:
            print("Enter User ID >")
            self.renderer.print_prompt()
            return "kick_user"
        
        if "awaiting_confirmation" in self.temp_data:
            # Show confirmation prompt
            try:
                member = await self.selected_guild.fetch_member(self.temp_data["user_id"])
                print(f"Username: {member.name}")
                print(f"ID: {member.id}")
                print(f"Reason: {self.temp_data['reason']}")
                print("\nConfirm kick? [Y/N]")
                self.renderer.print_prompt()
            except:
                self.renderer.print_error("Member not found.")
                self.temp_data.clear()
            return "kick_user"
        
        # Display user info
        user_id = self.temp_data["user_id"]
        print(f"User ID: {user_id}")
        print("\nReason >")
        self.renderer.print_prompt()
        
        return "kick_user"
    
    async def show_timeout_user(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("TIMEOUT USER")
        
        if "user_id" not in self.temp_data:
            print("Enter User ID >")
            self.renderer.print_prompt()
            return "timeout_user"
        
        if "duration" not in self.temp_data:
            print(f"User ID: {self.temp_data['user_id']}")
            print("\nDuration in minutes >")
            self.renderer.print_prompt()
            return "timeout_user"
        
        if "awaiting_confirmation" in self.temp_data:
            # Show confirmation prompt
            try:
                member = await self.selected_guild.fetch_member(self.temp_data["user_id"])
                print(f"Username: {member.name}")
                print(f"ID: {member.id}")
                print(f"Duration: {self.temp_data['duration']} minutes")
                print(f"Reason: {self.temp_data['reason']}")
                print("\nConfirm timeout? [Y/N]")
                self.renderer.print_prompt()
            except:
                self.renderer.print_error("Member not found.")
                self.temp_data.clear()
            return "timeout_user"
        
        print(f"User ID: {self.temp_data['user_id']}")
        print(f"Duration: {self.temp_data['duration']} minutes")
        print("\nReason >")
        self.renderer.print_prompt()
        
        return "timeout_user"
    
    async def show_remove_timeout(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("REMOVE TIMEOUT")
        
        if "user_id" not in self.temp_data:
            print("Enter User ID >")
            self.renderer.print_prompt()
            return "remove_timeout"
        
        if "awaiting_confirmation" in self.temp_data:
            # Show confirmation prompt
            try:
                member = await self.selected_guild.fetch_member(self.temp_data["user_id"])
                print(f"Username: {member.name}")
                print(f"ID: {member.id}")
                print("\nConfirm remove timeout? [Y/N]")
                self.renderer.print_prompt()
            except:
                self.renderer.print_error("Member not found.")
                self.temp_data.clear()
            return "remove_timeout"
        
        print("Enter User ID >")
        self.renderer.print_prompt()
        
        return "remove_timeout"
    
    async def show_mass_ban(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("MASS BAN")
        
        if "confirmed" not in self.temp_data:
            eligible_count = self.temp_data.get('eligible_count', 0)
            skipped_count = self.temp_data.get('skipped_count', 0)
            detected_count = eligible_count + skipped_count
            print(f"Server: {self.selected_guild.name}")
            print()
            print(f"Members detected : {detected_count}")
            print(f"Eligible          : {eligible_count}")
            print(f"Skipped           : {skipped_count}")
            print()
            print("The Heaven Moderation System bot will attempt to ban all eligible members.")
            print()
            print("Type exactly:")
            print("CONFIRM MASS BAN")
            print()
            print(">")
            self.renderer.print_prompt()
            return "mass_ban"
        
        self.renderer.print_info("Processing...")
        return "mass_ban"
    
    async def show_mass_kick(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("MASS KICK")
        
        if "confirmed" not in self.temp_data:
            eligible_count = self.temp_data.get('eligible_count', 0)
            skipped_count = self.temp_data.get('skipped_count', 0)
            detected_count = eligible_count + skipped_count
            print(f"Server: {self.selected_guild.name}")
            print()
            print(f"Members detected : {detected_count}")
            print(f"Eligible          : {eligible_count}")
            print(f"Skipped           : {skipped_count}")
            print()
            print("The Heaven Moderation System bot will attempt to kick all eligible members.")
            print()
            print("Type exactly:")
            print("CONFIRM MASS KICK")
            print()
            print(">")
            self.renderer.print_prompt()
            return "mass_kick"
        
        self.renderer.print_info("Processing...")
        return "mass_kick"
    
    async def show_delete_all_channels(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("DELETE ALL CHANNELS")
        
        if "confirmed" not in self.temp_data:
            print(f"Server: {self.selected_guild.name}")
            print(f"Channels: {self.temp_data.get('channel_count', 0)}")
            print()
            print("This will permanently delete the channels.")
            print()
            print("Type exactly:")
            print("DELETE ALL CHANNELS")
            print()
            print(">")
            self.renderer.print_prompt()
            return "delete_all_channels"
        
        self.renderer.print_info("Processing...")
        return "delete_all_channels"
    
    def show_create_channel(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("CREATE CHANNEL")
        
        if "name" not in self.temp_data:
            print("Channel name >")
            self.renderer.print_prompt()
            return "create_channel"
        
        if "type" not in self.temp_data:
            print(f"Channel name: {self.temp_data['name']}")
            print("\nChannel type (text/voice) >")
            self.renderer.print_prompt()
            return "create_channel"
        
        return "create_channel"
    
    def show_create_multiple_channels(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("CREATE MULTIPLE CHANNELS")
        
        if "count" not in self.temp_data:
            print("Number of channels >")
            self.renderer.print_prompt()
            return "create_multiple_channels"
        
        count = self.temp_data["count"]
        current_index = self.temp_data.get("current_index", 1)
        
        if current_index <= count:
            print(f"Channel {current_index} name >")
            self.renderer.print_prompt()
            return "create_multiple_channels"
        
        # Show confirmation
        print("Create these channels? [Y/N]")
        for i, name in enumerate(self.temp_data["channel_names"], 1):
            print(f"{i}. {name}")
        print("\n>")
        self.renderer.print_prompt()
        
        return "create_multiple_channels"
    
    async def handle_moderation_menu_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "server_menu"
        
        if user_input == '0':
            return "exit"
        
        try:
            selection = int(user_input)
            if selection == 1:
                self.temp_data.clear()
                return "ban_user"
            elif selection == 2:
                self.temp_data.clear()
                return "kick_user"
            elif selection == 3:
                self.temp_data.clear()
                return "timeout_user"
            elif selection == 4:
                self.temp_data.clear()
                return "remove_timeout"
            elif selection == 5:
                self.temp_data.clear()
                # Get eligible members
                eligible, skipped = await self.moderation_ops.get_eligible_members_for_ban()
                self.temp_data["eligible_count"] = len(eligible)
                self.temp_data["eligible_members"] = eligible
                self.temp_data["skipped_count"] = len(skipped)
                return "mass_ban"
            elif selection == 6:
                self.temp_data.clear()
                # Get eligible members
                eligible, skipped = await self.moderation_ops.get_eligible_members_for_kick()
                self.temp_data["eligible_count"] = len(eligible)
                self.temp_data["eligible_members"] = eligible
                self.temp_data["skipped_count"] = len(skipped)
                return "mass_kick"
            elif selection == 7:
                self.temp_data.clear()
                self.temp_data["return_to"] = "moderation_menu"
                return "warn_user"
            elif selection == 8:
                self.temp_data.clear()
                self.temp_data["return_to"] = "moderation_menu"
                return "view_warnings"
            elif selection == 9:
                self.temp_data.clear()
                return "unban_user"
            elif selection == 10:
                self.temp_data.clear()
                self.server_ops = ServerManagementOperations(self.bot, self.selected_guild)
                self.server_ops.set_renderer(self.renderer)
                return "purge_messages"
            elif selection == 11:
                self.temp_data.clear()
                self.server_ops = ServerManagementOperations(self.bot, self.selected_guild)
                self.server_ops.set_renderer(self.renderer)
                return "slowmode"
            elif selection == 12:
                self.temp_data.clear()
                self.server_ops = ServerManagementOperations(self.bot, self.selected_guild)
                self.server_ops.set_renderer(self.renderer)
                return "lockdown_menu"
            elif selection == 13:
                return "view_modlog"
            elif selection == 14:
                self.temp_data.clear()
                return "tempban_user"
            elif selection == 15:
                self.temp_data.clear()
                return "quarantine_menu"
            elif selection == 16:
                self.temp_data.clear()
                return "view_case"
            elif selection == 17:
                self.temp_data.clear()
                return "tickets_menu"
            else:
                self.renderer.print_error("Invalid selection.")
                return "moderation_menu"
        except ValueError:
            self.renderer.print_error("Invalid selection.")
            return "moderation_menu"
    
    async def handle_server_management_menu_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "server_menu"
        
        if user_input == '0':
            return "exit"
        
        try:
            selection = int(user_input)
            if selection == 1:
                self.temp_data.clear()
                self.temp_data["channel_count"] = len(self.selected_guild.channels)
                return "delete_all_channels"
            elif selection == 2:
                self.temp_data.clear()
                return "create_channel"
            elif selection == 3:
                self.temp_data.clear()
                return "create_multiple_channels"
            else:
                self.renderer.print_error("Invalid selection.")
                return "server_management_menu"
        except ValueError:
            self.renderer.print_error("Invalid selection.")
            return "server_management_menu"
    
    async def handle_ban_user_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        
        if user_input == '0':
            return "exit"
        
        if "user_id" not in self.temp_data:
            self.temp_data["user_id"] = user_input.strip()
            return "ban_user"
        
        if "awaiting_confirmation" in self.temp_data:
            if user_input.strip().upper() == 'Y':
                # Execute ban
                success, message = await self.moderation_ops.ban_user(
                    self.temp_data["user_id"],
                    self.temp_data["reason"]
                )
                if success:
                    self.renderer.print_success(message)
                else:
                    self.renderer.print_error(message)
                self.temp_data.clear()
                return "moderation_menu"
            else:
                self.renderer.print_info("Operation cancelled.")
                self.temp_data.clear()
                return "moderation_menu"
        
        # We have user_id, this is the reason
        reason = user_input.strip()
        
        # We need another step for confirmation, so store reason
        self.temp_data["reason"] = reason
        self.temp_data["awaiting_confirmation"] = True
        return "ban_user"
    
    async def handle_kick_user_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        
        if user_input == '0':
            return "exit"
        
        if "user_id" not in self.temp_data:
            self.temp_data["user_id"] = user_input.strip()
            return "kick_user"
        
        if "awaiting_confirmation" in self.temp_data:
            if user_input.strip().upper() == 'Y':
                # Execute kick
                success, message = await self.moderation_ops.kick_user(
                    self.temp_data["user_id"],
                    self.temp_data["reason"]
                )
                if success:
                    self.renderer.print_success(message)
                else:
                    self.renderer.print_error(message)
                self.temp_data.clear()
                return "moderation_menu"
            else:
                self.renderer.print_info("Operation cancelled.")
                self.temp_data.clear()
                return "moderation_menu"
        
        # We have user_id, this is the reason
        reason = user_input.strip()
        
        # We need another step for confirmation, so store reason
        self.temp_data["reason"] = reason
        self.temp_data["awaiting_confirmation"] = True
        return "kick_user"
    
    async def handle_timeout_user_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        
        if user_input == '0':
            return "exit"
        
        if "user_id" not in self.temp_data:
            self.temp_data["user_id"] = user_input.strip()
            return "timeout_user"
        
        if "duration" not in self.temp_data:
            try:
                duration = int(user_input.strip())
                if duration <= 0:
                    self.renderer.print_error("Duration must be positive.")
                    return "timeout_user"
                self.temp_data["duration"] = duration
            except ValueError:
                self.renderer.print_error("Invalid duration. Enter a number.")
                return "timeout_user"
            return "timeout_user"
        
        if "awaiting_confirmation" in self.temp_data:
            if user_input.strip().upper() == 'Y':
                # Execute timeout
                success, message = await self.moderation_ops.timeout_user(
                    self.temp_data["user_id"],
                    self.temp_data["duration"],
                    self.temp_data["reason"]
                )
                if success:
                    self.renderer.print_success(message)
                else:
                    self.renderer.print_error(message)
                self.temp_data.clear()
                return "moderation_menu"
            else:
                self.renderer.print_info("Operation cancelled.")
                self.temp_data.clear()
                return "moderation_menu"
        
        # We have duration, this is the reason
        reason = user_input.strip()
        
        # We need another step for confirmation, so store reason
        self.temp_data["reason"] = reason
        self.temp_data["awaiting_confirmation"] = True
        return "timeout_user"
    
    async def handle_remove_timeout_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        
        if user_input == '0':
            return "exit"
        
        if "user_id" not in self.temp_data:
            user_id = user_input.strip()
            self.temp_data["user_id"] = user_id
            return "remove_timeout"
        
        if "awaiting_confirmation" in self.temp_data:
            if user_input.strip().upper() == 'Y':
                # Execute remove timeout
                success, message = await self.moderation_ops.remove_timeout(
                    self.temp_data["user_id"]
                )
                if success:
                    self.renderer.print_success(message)
                else:
                    self.renderer.print_error(message)
                self.temp_data.clear()
                return "moderation_menu"
            else:
                self.renderer.print_info("Operation cancelled.")
                self.temp_data.clear()
                return "moderation_menu"
        
        # We need another step for confirmation
        self.temp_data["awaiting_confirmation"] = True
        return "remove_timeout"
    
    async def handle_mass_ban_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        
        if user_input == '0':
            return "exit"
        
        if "confirmed" not in self.temp_data:
            if user_input.strip() == "CONFIRM MASS BAN":
                self.temp_data["confirmed"] = True
                return "mass_ban"
            else:
                self.renderer.print_error("Confirmation failed. Operation cancelled.")
                self.temp_data.clear()
                return "moderation_menu"
        
        # Execute mass ban
        eligible = self.temp_data["eligible_members"]
        skipped = self.temp_data["skipped_count"]
        
        self.renderer.print_info(f"Eligible: {len(eligible)}")
        self.renderer.print_info(f"Skipped: {skipped}")
        print()
        
        successful, failed, failed_reasons = await self.moderation_ops.mass_ban_members(eligible)
        
        self.renderer.print_info("Operation complete.")
        self.renderer.print_info(f"Successful: {successful}")
        self.renderer.print_info(f"Failed: {failed}")
        
        if failed_reasons:
            print("\nFailed details:")
            for reason in failed_reasons[:5]:  # Show first 5 failures
                print(f"  - {reason}")
        
        self.temp_data.clear()
        return "moderation_menu"
    
    async def handle_mass_kick_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        
        if user_input == '0':
            return "exit"
        
        if "confirmed" not in self.temp_data:
            if user_input.strip() == "CONFIRM MASS KICK":
                self.temp_data["confirmed"] = True
                return "mass_kick"
            else:
                self.renderer.print_error("Confirmation failed. Operation cancelled.")
                self.temp_data.clear()
                return "moderation_menu"
        
        # Execute mass kick
        eligible = self.temp_data["eligible_members"]
        skipped = self.temp_data["skipped_count"]
        
        self.renderer.print_info(f"Eligible: {len(eligible)}")
        self.renderer.print_info(f"Skipped: {skipped}")
        print()
        
        successful, failed, failed_reasons = await self.moderation_ops.mass_kick_members(eligible)
        
        self.renderer.print_info("Operation complete.")
        self.renderer.print_info(f"Successful: {successful}")
        self.renderer.print_info(f"Failed: {failed}")
        
        if failed_reasons:
            print("\nFailed details:")
            for reason in failed_reasons[:5]:  # Show first 5 failures
                print(f"  - {reason}")
        
        self.temp_data.clear()
        return "moderation_menu"
    
    async def handle_delete_all_channels_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "server_management_menu"
        
        if user_input == '0':
            return "exit"
        
        if "confirmed" not in self.temp_data:
            if user_input.strip() == "DELETE ALL CHANNELS":
                self.temp_data["confirmed"] = True
                return "delete_all_channels"
            else:
                self.renderer.print_error("Confirmation failed. Operation cancelled.")
                self.temp_data.clear()
                return "server_management_menu"
        
        # Execute delete all channels
        successful, failed, failed_reasons = await self.server_ops.delete_all_channels()
        
        self.renderer.print_info("Operation complete.")
        self.renderer.print_info(f"Successful: {successful}")
        self.renderer.print_info(f"Failed: {failed}")
        
        if failed_reasons:
            print("\nFailed details:")
            for reason in failed_reasons[:5]:  # Show first 5 failures
                print(f"  - {reason}")
        
        self.temp_data.clear()
        return "server_management_menu"
    
    async def handle_create_channel_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "server_management_menu"
        
        if user_input == '0':
            return "exit"
        
        if "name" not in self.temp_data:
            self.temp_data["name"] = user_input.strip()
            return "create_channel"
        
        if "type" not in self.temp_data:
            channel_type = user_input.strip().lower()
            if channel_type not in ['text', 'voice']:
                self.renderer.print_error("Channel type must be 'text' or 'voice'.")
                return "create_channel"
            self.temp_data["type"] = channel_type
            
            # Create the channel
            success, message = await self.server_ops.create_channel(
                self.temp_data["name"],
                self.temp_data["type"]
            )
            
            if success:
                self.renderer.print_success(message)
            else:
                self.renderer.print_error(message)
            
            self.temp_data.clear()
            return "server_management_menu"
        
        return "server_management_menu"
    
    async def handle_create_multiple_channels_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "server_management_menu"
        
        if user_input == '0':
            return "exit"
        
        if "count" not in self.temp_data:
            try:
                count = int(user_input.strip())
                if count <= 0 or count > 50:
                    self.renderer.print_error("Number must be between 1 and 50.")
                    return "create_multiple_channels"
                self.temp_data["count"] = count
                self.temp_data["current_index"] = 1
                self.temp_data["channel_names"] = []
            except ValueError:
                self.renderer.print_error("Invalid number.")
                return "create_multiple_channels"
            return "create_multiple_channels"
        
        count = self.temp_data["count"]
        current_index = self.temp_data["current_index"]
        
        if current_index <= count:
            # Collect channel name
            name = user_input.strip()
            if not name or len(name) < 2 or len(name) > 100:
                self.renderer.print_error("Channel name must be 2-100 characters.")
                return "create_multiple_channels"
            
            self.temp_data["channel_names"].append(name)
            self.temp_data["current_index"] = current_index + 1
            return "create_multiple_channels"
        
        # We have all names, check confirmation
        if user_input.strip().upper() == 'Y':
            # Create channels
            self.renderer.print_info("Creating channels...")
            successful, failed, failed_reasons = await self.server_ops.create_multiple_channels(self.temp_data["channel_names"])
            
            self.renderer.print_info(f"[OK] Created {successful} channels.")
            if failed > 0:
                self.renderer.print_info(f"Failed: {failed}")
                for reason in failed_reasons[:5]:
                    print(f"  - {reason}")
            
            self.temp_data.clear()
            return "server_management_menu"
        else:
            self.renderer.print_info("Operation cancelled.")
            self.temp_data.clear()
            return "server_management_menu"

    # ------------------------------------------------------------------
    # Heaven Moderation System v2 — warns, unban, purge, slowmode, lockdown,
    # AutoMod status, modlog, server info
    # ------------------------------------------------------------------
    def _warn_store(self):
        return getattr(self.bot, "warn_store", None)

    def _case_store(self):
        return getattr(self.bot, "case_store", None)

    def _warn_limit(self):
        return getattr(getattr(self.bot, "settings", None), "warn_limit", 3)

    def _log_case(self, action, user_id, reason, moderator_id=0):
        store = self._case_store()
        if store is not None:
            try:
                return store.add_case(self.selected_guild.id, action, int(user_id),
                                      moderator_id=moderator_id, reason=reason)
            except (ValueError, TypeError):
                pass
        return None

    def _text_channels(self):
        guild = self.selected_guild
        channels = getattr(guild, "text_channels", None)
        if channels is not None:
            return list(channels)
        return [c for c in getattr(guild, "channels", [])
                if getattr(c, "type", None) is not None
                and "text" in str(getattr(c, "type", "")).lower()]

    def _return_to(self):
        return self.temp_data.pop("return_to", "moderation_menu")

    # -- warnings menu ---------------------------------------------------
    def show_warnings_menu(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("WARNINGS")
        print("[1] Warn User")
        print("[2] View Warnings")
        print("[3] Clear Warnings")
        print()
        print("[B] Back")
        print("[0] Exit\n")
        self.renderer.print_prompt()
        return "warnings_menu"

    async def handle_warnings_menu_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "server_menu"
        if user_input == '0':
            return "exit"
        try:
            selection = int(user_input)
        except ValueError:
            self.renderer.print_error("Invalid selection.")
            return "warnings_menu"
        if selection == 1:
            self.temp_data.clear()
            self.temp_data["return_to"] = "warnings_menu"
            return "warn_user"
        if selection == 2:
            self.temp_data.clear()
            self.temp_data["return_to"] = "warnings_menu"
            return "view_warnings"
        if selection == 3:
            self.temp_data.clear()
            self.temp_data["return_to"] = "warnings_menu"
            return "clear_warnings"
        self.renderer.print_error("Invalid selection.")
        return "warnings_menu"

    # -- warn user --------------------------------------------------------
    async def show_warn_user(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("WARN USER")
        if "user_id" not in self.temp_data:
            print("Enter User ID >")
            self.renderer.print_prompt()
            return "warn_user"
        if "awaiting_confirmation" in self.temp_data:
            print(f"User ID: {self.temp_data['user_id']}")
            print(f"Reason: {self.temp_data['reason']}")
            print("\nConfirm warn? [Y/N]")
            self.renderer.print_prompt()
            return "warn_user"
        print(f"User ID: {self.temp_data['user_id']}")
        print("\nReason >")
        self.renderer.print_prompt()
        return "warn_user"

    async def handle_warn_user_input(self, user_input):
        if user_input.lower() == 'b':
            target = self._return_to()
            self.temp_data.clear()
            return target
        if user_input == '0':
            return "exit"
        if "user_id" not in self.temp_data:
            self.temp_data["user_id"] = user_input.strip()
            return "warn_user"
        if "awaiting_confirmation" in self.temp_data:
            target = self._return_to()
            if user_input.strip().upper() == 'Y':
                store = self._warn_store()
                if store is None:
                    self.renderer.print_error("Warn store is not available (bot not started).")
                else:
                    warn = store.add_warn(self.selected_guild.id,
                                          int(self.temp_data["user_id"]), 0,
                                          self.temp_data["reason"])
                    total = store.count_warnings(self.selected_guild.id,
                                                 int(self.temp_data["user_id"]))
                    self._log_case("Warn", self.temp_data["user_id"],
                                   self.temp_data["reason"])
                    self.renderer.print_success(
                        f"Warn #{warn['case_number']} recorded. "
                        f"Total strikes: {total}")
                    from bot.warns import describe_step, next_escalation_action
                    step = next_escalation_action(total, self._ladder())
                    if step is not None:
                        self.renderer.print_info(
                            f"Next strike: {describe_step(step)}. "
                            f"(Escalation actions apply automatically via /warn in Discord.)")
                self.temp_data.clear()
                return target
            self.renderer.print_info("Operation cancelled.")
            self.temp_data.clear()
            return target
        self.temp_data["reason"] = user_input.strip() or "No reason given"
        self.temp_data["awaiting_confirmation"] = True
        return "warn_user"

    # -- view warnings ----------------------------------------------------
    async def show_view_warnings(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("VIEW WARNINGS")
        if "user_id" not in self.temp_data:
            print("Enter User ID >")
            self.renderer.print_prompt()
            return "view_warnings"
        store = self._warn_store()
        if store is None:
            self.renderer.print_error("Warn store is not available (bot not started).")
        else:
            cfg = self._guild_settings()
            decay = cfg.get("warn_decay_days", 90) if isinstance(cfg, dict) else 90
            total = store.count_warnings(self.selected_guild.id,
                                         int(self.temp_data["user_id"]))
            warns = store.list_warnings(self.selected_guild.id,
                                        int(self.temp_data["user_id"]),
                                        decay_days=decay)
            decay_note = (f" (warns decay after {decay} days; "
                          f"{total - len(warns)} expired hidden)"
                          if decay and total > len(warns)
                          else (f" (warns decay after {decay} days)"
                                if decay else " (warns never decay)"))
            if not warns:
                print(f"\nNo active warnings for user {self.temp_data['user_id']}."
                      f"{decay_note}")
            else:
                print(f"\nActive warnings{decay_note}:")
                for w in warns:
                    print(f"#{w['case_number']} — {w['reason']} "
                          f"(by <{w['moderator_id']}>, {w['created_at'][:10]})")
        print("\n[B] Back")
        self.renderer.print_prompt()
        return "view_warnings"

    async def handle_view_warnings_input(self, user_input):
        if "user_id" not in self.temp_data:
            if user_input.lower() == 'b' or user_input == '0':
                target = self._return_to()
                self.temp_data.clear()
                return target if user_input.lower() == 'b' else "exit"
            self.temp_data["user_id"] = user_input.strip()
            return "view_warnings"
        target = self._return_to()
        self.temp_data.clear()
        return target

    # -- clear warnings ---------------------------------------------------
    async def show_clear_warnings(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("CLEAR WARNINGS")
        if "user_id" not in self.temp_data:
            print("Enter User ID >")
            self.renderer.print_prompt()
            return "clear_warnings"
        print(f"User ID: {self.temp_data['user_id']}")
        print("\nClear ALL warnings for this user? [Y/N]")
        self.renderer.print_prompt()
        return "clear_warnings"

    async def handle_clear_warnings_input(self, user_input):
        if user_input.lower() == 'b':
            target = self._return_to()
            self.temp_data.clear()
            return target
        if user_input == '0':
            return "exit"
        if "user_id" not in self.temp_data:
            self.temp_data["user_id"] = user_input.strip()
            return "clear_warnings"
        target = self._return_to()
        if user_input.strip().upper() == 'Y':
            store = self._warn_store()
            if store is None:
                self.renderer.print_error("Warn store is not available (bot not started).")
            else:
                removed = store.clear_warnings(self.selected_guild.id,
                                               int(self.temp_data["user_id"]))
                self._log_case("Clear warns", self.temp_data["user_id"],
                               f"Cleared {removed} warning(s)")
                self.renderer.print_success(f"Removed {removed} warning(s).")
        else:
            self.renderer.print_info("Operation cancelled.")
        self.temp_data.clear()
        return target

    # -- unban ------------------------------------------------------------
    async def show_unban_user(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("UNBAN USER")
        if "user_id" not in self.temp_data:
            print("Enter User ID >")
            self.renderer.print_prompt()
            return "unban_user"
        if "awaiting_confirmation" in self.temp_data:
            print(f"User ID: {self.temp_data['user_id']}")
            print(f"Reason: {self.temp_data['reason']}")
            print("\nConfirm unban? [Y/N]")
            self.renderer.print_prompt()
            return "unban_user"
        print(f"User ID: {self.temp_data['user_id']}")
        print("\nReason >")
        self.renderer.print_prompt()
        return "unban_user"

    async def handle_unban_user_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        if user_input == '0':
            return "exit"
        if "user_id" not in self.temp_data:
            self.temp_data["user_id"] = user_input.strip()
            return "unban_user"
        if "awaiting_confirmation" in self.temp_data:
            if user_input.strip().upper() == 'Y':
                success, message = await self.moderation_ops.unban_user(
                    self.temp_data["user_id"], self.temp_data["reason"])
                if success:
                    self._log_case("Unban", self.temp_data["user_id"],
                                   self.temp_data["reason"])
                    self.renderer.print_success(message)
                else:
                    self.renderer.print_error(message)
                self.temp_data.clear()
                return "moderation_menu"
            self.renderer.print_info("Operation cancelled.")
            self.temp_data.clear()
            return "moderation_menu"
        self.temp_data["reason"] = user_input.strip() or "No reason given"
        self.temp_data["awaiting_confirmation"] = True
        return "unban_user"

    # -- purge ------------------------------------------------------------
    async def show_purge_messages(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("PURGE MESSAGES")
        channels = self._text_channels()
        if "channel_index" not in self.temp_data:
            if not channels:
                self.renderer.print_error("No text channels found.")
                return "purge_messages"
            for i, ch in enumerate(channels, 1):
                print(f"[{i}] #{ch.name}")
            print("\nSelect channel >")
            self.renderer.print_prompt()
            return "purge_messages"
        if "amount" not in self.temp_data:
            print(f"Channel: #{channels[self.temp_data['channel_index']].name}")
            print("\nHow many messages to delete (1-100) >")
            self.renderer.print_prompt()
            return "purge_messages"
        print(f"Channel: #{channels[self.temp_data['channel_index']].name}")
        print(f"Amount: {self.temp_data['amount']}")
        print("\nConfirm purge? [Y/N]")
        self.renderer.print_prompt()
        return "purge_messages"

    async def handle_purge_messages_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        if user_input == '0':
            return "exit"
        channels = self._text_channels()
        if "channel_index" not in self.temp_data:
            try:
                idx = int(user_input.strip()) - 1
                if not 0 <= idx < len(channels):
                    raise ValueError
            except ValueError:
                self.renderer.print_error("Invalid channel selection.")
                return "purge_messages"
            self.temp_data["channel_index"] = idx
            return "purge_messages"
        if "amount" not in self.temp_data:
            try:
                amount = int(user_input.strip())
                if not 1 <= amount <= 100:
                    raise ValueError
            except ValueError:
                self.renderer.print_error("Amount must be between 1 and 100.")
                return "purge_messages"
            self.temp_data["amount"] = amount
            return "purge_messages"
        if user_input.strip().upper() == 'Y':
            channel = channels[self.temp_data["channel_index"]]
            deleted, error = await self.server_ops.purge_messages(
                channel, self.temp_data["amount"])
            if error:
                self.renderer.print_error(error)
            else:
                self._log_case("Purge", 0, f"Purged {deleted} messages in #{channel.name}")
                self.renderer.print_success(f"Deleted {deleted} message(s) in #{channel.name}.")
        else:
            self.renderer.print_info("Operation cancelled.")
        self.temp_data.clear()
        return "moderation_menu"

    # -- slowmode ---------------------------------------------------------
    async def show_slowmode(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("SLOWMODE")
        channels = self._text_channels()
        if "channel_index" not in self.temp_data:
            if not channels:
                self.renderer.print_error("No text channels found.")
                return "slowmode"
            for i, ch in enumerate(channels, 1):
                current = getattr(ch, "slowmode_delay", 0)
                print(f"[{i}] #{ch.name} (current: {current}s)")
            print("\nSelect channel >")
            self.renderer.print_prompt()
            return "slowmode"
        print(f"Channel: #{channels[self.temp_data['channel_index']].name}")
        print("\nSlowmode delay in seconds (0 = off, max 21600) >")
        self.renderer.print_prompt()
        return "slowmode"

    async def handle_slowmode_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        if user_input == '0':
            return "exit"
        channels = self._text_channels()
        if "channel_index" not in self.temp_data:
            try:
                idx = int(user_input.strip()) - 1
                if not 0 <= idx < len(channels):
                    raise ValueError
            except ValueError:
                self.renderer.print_error("Invalid channel selection.")
                return "slowmode"
            self.temp_data["channel_index"] = idx
            return "slowmode"
        try:
            seconds = int(user_input.strip())
        except ValueError:
            self.renderer.print_error("Enter a number of seconds.")
            return "slowmode"
        channel = channels[self.temp_data["channel_index"]]
        ok, message = await self.server_ops.set_slowmode(channel, seconds)
        if ok:
            self._log_case("Slowmode", 0, message)
            self.renderer.print_success(message)
        else:
            self.renderer.print_error(message)
        self.temp_data.clear()
        return "moderation_menu"

    # -- lockdown ---------------------------------------------------------
    async def show_lockdown_menu(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("LOCKDOWN / UNLOCK")
        channels = self._text_channels()
        if "channel_index" not in self.temp_data:
            if not channels:
                self.renderer.print_error("No text channels found.")
                return "lockdown_menu"
            for i, ch in enumerate(channels, 1):
                print(f"[{i}] #{ch.name}")
            print("\nSelect channel >")
            self.renderer.print_prompt()
            return "lockdown_menu"
        print(f"Channel: #{channels[self.temp_data['channel_index']].name}")
        print("\n[1] Lock channel   [2] Unlock channel")
        print("\nSelect >")
        self.renderer.print_prompt()
        return "lockdown_menu"

    async def handle_lockdown_menu_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        if user_input == '0':
            return "exit"
        channels = self._text_channels()
        if "channel_index" not in self.temp_data:
            try:
                idx = int(user_input.strip()) - 1
                if not 0 <= idx < len(channels):
                    raise ValueError
            except ValueError:
                self.renderer.print_error("Invalid channel selection.")
                return "lockdown_menu"
            self.temp_data["channel_index"] = idx
            return "lockdown_menu"
        if user_input.strip() not in ("1", "2"):
            self.renderer.print_error("Enter 1 to lock or 2 to unlock.")
            return "lockdown_menu"
        locked = user_input.strip() == "1"
        channel = channels[self.temp_data["channel_index"]]
        ok, message = await self.server_ops.set_lockdown(channel, locked)
        if ok:
            self._log_case("Lockdown" if locked else "Unlock", 0, message)
            self.renderer.print_success(message)
        else:
            self.renderer.print_error(message)
        self.temp_data.clear()
        return "moderation_menu"

    # -- automod status / config view -------------------------------------
    def show_automod_menu(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("AUTOMOD STATUS")
        cfg = _load_automod_config(self.bot)
        print(f"Enabled       : {cfg.get('enabled')}")
        print(f"Spam          : {cfg['spam']['messages']} msgs / "
              f"{cfg['spam']['window_seconds']}s -> {cfg['spam']['action']}")
        print(f"Invite filter : {cfg['invite_filter']['enabled']} "
              f"-> {cfg['invite_filter']['action']}")
        print(f"Bad words     : {cfg['bad_words']['enabled']} "
              f"({len(cfg['bad_words']['words'])} words) -> {cfg['bad_words']['action']}")
        print(f"Caps          : {cfg['caps']['enabled']} "
              f"(min {cfg['caps']['min_length']} chars, {int(cfg['caps']['ratio'] * 100)}%)")
        print(f"Mass mention  : {cfg['mass_mention']['enabled']} "
              f"(>{cfg['mass_mention']['max_mentions']}) -> {cfg['mass_mention']['action']}")
        print(f"Link filter   : {cfg['link_filter']['enabled']} "
              f"-> {cfg['link_filter']['action']}")
        raid = cfg.get("raid", {})
        print(f"Raid protect  : {raid.get('enabled')} "
              f"({raid.get('join_threshold')} joins / {raid.get('window_seconds')}s, "
              f"min age {raid.get('min_account_age_days')}d, "
              f"auto-lockdown: {raid.get('auto_lockdown')})")
        from bot.warns import describe_step
        print("Strike ladder  : " + ", ".join(
            f"{s['strikes']}->{describe_step(s)}" for s in self._ladder()))
        print()
        print("Edit config/automod.json to change rules, then restart the bot.")
        print()
        print("[B] Back")
        print("[0] Exit\n")
        self.renderer.print_prompt()
        return "automod_menu"

    async def handle_automod_menu_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "server_menu"
        if user_input == '0':
            return "exit"
        self.renderer.print_info("Press B to go back.")
        return "automod_menu"

    # -- view modlog -------------------------------------------------------
    def show_view_modlog(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("MODLOG — RECENT CASES")
        store = self._case_store()
        if store is None:
            self.renderer.print_error("Case store is not available (bot not started).")
        else:
            cases = store.recent_cases(self.selected_guild.id, 10)
            if not cases:
                print("\nNo moderation cases recorded yet.")
            else:
                print()
                for c in cases:
                    print(f"#{c['case_number']} {c['action']} — user {c['user_id']} "
                          f"({c['reason'][:60]})")
        print("\n[B] Back")
        self.renderer.print_prompt()
        return "view_modlog"

    async def handle_view_modlog_input(self, user_input):
        if user_input == '0':
            return "exit"
        return "moderation_menu"

    # -- server info -------------------------------------------------------
    def show_server_info(self):
        self.renderer.clear_screen()
        guild = self.selected_guild
        self.renderer.print_server_header(guild.name.upper())
        self.renderer.print_server_info(
            guild.member_count,
            len(guild.channels),
            len(guild.roles),
        )
        print(f"ID    : {guild.id}")
        print(f"Owner : {guild.owner}")
        print(f"Created: {getattr(guild, 'created_at', '?')}")
        print()
        print("[B] Back")
        print("[0] Exit\n")
        self.renderer.print_prompt()
        return "server_info"

    async def handle_server_info_input(self, user_input):
        if user_input.lower() == 'b':
            return "server_menu"
        if user_input == '0':
            return "exit"
        return "server_menu"

    # ------------------------------------------------------------------
    # Heaven Moderation System v3 — tempban, quarantine, view case, settings
    # ------------------------------------------------------------------
    def _guild_settings(self):
        store = getattr(self.bot, "guild_settings", None)
        if store is None:
            return {}
        try:
            return store.get_settings(self.selected_guild.id)
        except Exception:
            return {}

    def _ladder(self):
        from bot.warns import DEFAULT_LADDER, describe_step  # noqa: F401
        store = getattr(self.bot, "guild_settings", None)
        if store is not None:
            try:
                return store.get_escalation_ladder(self.selected_guild.id)
            except Exception:
                pass
        return DEFAULT_LADDER

    async def _fetch_member(self, user_id):
        try:
            return await self.selected_guild.fetch_member(int(user_id))
        except Exception:
            return None

    # -- tempban ----------------------------------------------------------
    async def show_tempban_user(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("TEMPBAN USER")
        if "user_id" not in self.temp_data:
            print("Enter User ID >")
            self.renderer.print_prompt()
            return "tempban_user"
        if "duration" not in self.temp_data:
            print(f"User ID: {self.temp_data['user_id']}")
            print("\nDuration in minutes (max 40320) >")
            self.renderer.print_prompt()
            return "tempban_user"
        if "awaiting_confirmation" in self.temp_data:
            print(f"User ID: {self.temp_data['user_id']}")
            print(f"Duration: {self.temp_data['duration']} minutes")
            print(f"Reason: {self.temp_data['reason']}")
            print("\nConfirm tempban? (auto-unban when it expires) [Y/N]")
            self.renderer.print_prompt()
            return "tempban_user"
        print(f"User ID: {self.temp_data['user_id']}")
        print(f"Duration: {self.temp_data['duration']} minutes")
        print("\nReason >")
        self.renderer.print_prompt()
        return "tempban_user"

    async def handle_tempban_user_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        if user_input == '0':
            return "exit"
        if "user_id" not in self.temp_data:
            self.temp_data["user_id"] = user_input.strip()
            return "tempban_user"
        if "duration" not in self.temp_data:
            try:
                duration = int(user_input.strip())
                if duration < 1 or duration > 40320:
                    raise ValueError
            except ValueError:
                self.renderer.print_error("Duration must be 1-40320 minutes.")
                return "tempban_user"
            self.temp_data["duration"] = duration
            return "tempban_user"
        if "awaiting_confirmation" in self.temp_data:
            if user_input.strip().upper() == 'Y':
                success, message = await self.moderation_ops.tempban_user(
                    self.temp_data["user_id"], self.temp_data["duration"],
                    self.temp_data["reason"])
                if success:
                    self._log_case("Tempban", self.temp_data["user_id"],
                                   f"{self.temp_data['reason']} "
                                   f"({self.temp_data['duration']} min)")
                    self.renderer.print_success(message)
                else:
                    self.renderer.print_error(message)
                self.temp_data.clear()
                return "moderation_menu"
            self.renderer.print_info("Operation cancelled.")
            self.temp_data.clear()
            return "moderation_menu"
        self.temp_data["reason"] = user_input.strip() or "No reason given"
        self.temp_data["awaiting_confirmation"] = True
        return "tempban_user"

    # -- quarantine -------------------------------------------------------
    async def show_quarantine_menu(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("QUARANTINE / UNQUARANTINE")
        if "action" not in self.temp_data:
            print("[1] Quarantine (strip roles, give Quarantined role)")
            print("[2] Unquarantine (restore saved roles)")
            print()
            print("[B] Back")
            print("[0] Exit\n")
            self.renderer.print_prompt()
            return "quarantine_menu"
        if "user_id" not in self.temp_data:
            print("Enter User ID >")
            self.renderer.print_prompt()
            return "quarantine_menu"
        if self.temp_data["action"] == "quarantine" and "reason" not in self.temp_data:
            print(f"User ID: {self.temp_data['user_id']}")
            print("\nReason >")
            self.renderer.print_prompt()
            return "quarantine_menu"
        verb = "Quarantine" if self.temp_data["action"] == "quarantine" else "Unquarantine"
        print(f"User ID: {self.temp_data['user_id']}")
        print(f"\nConfirm {verb.lower()}? [Y/N]")
        self.renderer.print_prompt()
        return "quarantine_menu"

    async def handle_quarantine_menu_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        if user_input == '0':
            return "exit"
        if "action" not in self.temp_data:
            if user_input.strip() == "1":
                self.temp_data["action"] = "quarantine"
            elif user_input.strip() == "2":
                self.temp_data["action"] = "unquarantine"
            else:
                self.renderer.print_error("Enter 1 to quarantine or 2 to unquarantine.")
            return "quarantine_menu"
        if "user_id" not in self.temp_data:
            self.temp_data["user_id"] = user_input.strip()
            return "quarantine_menu"
        if self.temp_data["action"] == "quarantine" and "reason" not in self.temp_data:
            self.temp_data["reason"] = user_input.strip() or "No reason given"
            return "quarantine_menu"
        if user_input.strip().upper() != 'Y':
            self.renderer.print_info("Operation cancelled.")
            self.temp_data.clear()
            return "moderation_menu"
        member = await self._fetch_member(self.temp_data["user_id"])
        if member is None:
            self.renderer.print_error("Member not found in this server.")
            self.temp_data.clear()
            return "moderation_menu"
        if self.temp_data["action"] == "quarantine":
            success, message = await self.moderation_ops.quarantine_user(
                member, self.temp_data.get("reason", "No reason given"))
            action_name = "Quarantine"
        else:
            success, message = await self.moderation_ops.unquarantine_user(member)
            action_name = "Unquarantine"
        if success:
            self._log_case(action_name, self.temp_data["user_id"], message)
            self.renderer.print_success(message)
        else:
            self.renderer.print_error(message)
        self.temp_data.clear()
        return "moderation_menu"

    # -- view case --------------------------------------------------------
    async def show_view_case(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("VIEW CASE")
        if "case_number" not in self.temp_data:
            print("Enter case number >")
            self.renderer.print_prompt()
            return "view_case"
        store = self._case_store()
        if store is None:
            self.renderer.print_error("Case store is not available (bot not started).")
        else:
            try:
                number = int(self.temp_data["case_number"])
            except (TypeError, ValueError):
                number = None
            case = store.get_case(self.selected_guild.id, number) if number else None
            if case is None:
                print(f"\nNo case #{self.temp_data['case_number']} in this server.")
            else:
                print()
                print(f"Case #{case['case_number']} — {case['action']}")
                print(f"User      : {case['user_id']}")
                print(f"Moderator : {case['moderator_id']}")
                print(f"Reason    : {case['reason']}")
                print(f"Recorded  : {case['created_at'][:19].replace('T', ' ')} UTC")
                if case["extra"]:
                    print(f"Details   : {case['extra']}")
        print("\n[B] Back")
        self.renderer.print_prompt()
        return "view_case"

    async def handle_view_case_input(self, user_input):
        if "case_number" not in self.temp_data:
            if user_input.lower() == 'b' or user_input == '0':
                self.temp_data.clear()
                return "moderation_menu" if user_input.lower() == 'b' else "exit"
            self.temp_data["case_number"] = user_input.strip()
            return "view_case"
        self.temp_data.clear()
        return "moderation_menu"

    # -- settings view ----------------------------------------------------
    def show_settings_menu(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("SETTINGS")
        cfg = self._guild_settings()
        modlog_id = cfg.get("modlog_channel_id")
        print(f"Modlog channel : {modlog_id if modlog_id else 'not set (SQLite only)'}")
        warn_limit = cfg.get("warn_limit")
        print(f"Warn limit     : {warn_limit if warn_limit is not None else self._warn_limit()} (env fallback)")
        print("Escalation ladder:")
        from bot.warns import describe_step
        for step in self._ladder():
            print(f"  {step['strikes']} strike(s) -> {describe_step(step)}")
        antinuke = cfg.get("antinuke", {})
        print(f"Anti-nuke      : {'enabled' if antinuke.get('enabled') else 'disabled'} "
              f"({antinuke.get('thresholds', {})})")
        print(f"Logging        : {cfg.get('log', {})}")
        quarantine_id = cfg.get("quarantine_role_id")
        print(f"Quarantine role: {quarantine_id if quarantine_id else 'not created yet'}")
        decay = cfg.get("warn_decay_days", 90)
        print(f"Warn decay     : {decay} days" if decay else "Warn decay     : never")
        print(f"Ghost-ping warn: {'on' if cfg.get('ghost_ping_warn') else 'off'} "
              f"(window {cfg.get('ghost_ping_window_seconds', 60)}s)")
        verification = cfg.get("verification", {})
        if verification.get("verified_role_id"):
            print(f"Verification   : channel {verification.get('channel_id')} -> "
                  f"role {verification.get('verified_role_id')}")
        else:
            print("Verification   : not set up (run /verify-setup)")
        print()
        print("Per-guild settings override config/automod.json and .env defaults.")
        print()
        print("[B] Back")
        print("[0] Exit\n")
        self.renderer.print_prompt()
        return "settings_menu"

    async def handle_settings_menu_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "server_menu"
        if user_input == '0':
            return "exit"
        self.renderer.print_info("Press B to go back.")
        return "settings_menu"

    # -- open tickets -----------------------------------------------------
    def show_tickets_menu(self):
        self.renderer.clear_screen()
        self.renderer.print_header()
        self.renderer.print_section_title("OPEN TICKETS")
        store = getattr(self.bot, "ticket_store", None)
        if store is None:
            self.renderer.print_error("Ticket store is not available (bot not started).")
        else:
            tickets = store.list_open_tickets(self.selected_guild.id)
            if not tickets:
                print("\nNo open tickets right now.")
            else:
                print()
                for t in tickets:
                    channel = self.selected_guild.get_channel(t["channel_id"])
                    where = f"#{channel.name}" if channel else f"(channel {t['channel_id']} gone)"
                    print(f"#{t['id']} {where} — user {t['user_id']}: "
                          f"{t['reason'][:60]}")
        print()
        print("[B] Back")
        print("[0] Exit\n")
        self.renderer.print_prompt()
        return "tickets_menu"

    async def handle_tickets_menu_input(self, user_input):
        if user_input.lower() == 'b':
            self.temp_data.clear()
            return "moderation_menu"
        if user_input == '0':
            return "exit"
        self.renderer.print_info("Press B to go back.")
        return "tickets_menu"
