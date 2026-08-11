import asyncio
from .renderer import TerminalRenderer
from operations.moderation import ModerationOperations
from operations.server_management import ServerManagementOperations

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
                # AutoMod (placeholder)
                self.renderer.print_info("AutoMod operations will be implemented in a future phase.")
                return "server_menu"
            elif selection == 4:
                # Users (placeholder)
                self.renderer.print_info("Users operations will be implemented in a future phase.")
                return "server_menu"
            elif selection == 5:
                # Server Information (placeholder)
                self.renderer.print_info("Server Information will be implemented in a future phase.")
                return "server_menu"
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
            print("The PhoenixGuard bot will attempt to ban all eligible members.")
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
            print("The PhoenixGuard bot will attempt to kick all eligible members.")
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
