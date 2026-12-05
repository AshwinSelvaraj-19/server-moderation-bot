import discord
import asyncio


class ServerManagementOperations:
    def __init__(self, bot, guild):
        self.bot = bot
        self.guild = guild
        self.renderer = None  # Will be set by menu handler
    
    def set_renderer(self, renderer):
        self.renderer = renderer
    
    def check_manage_channels_permission(self):
        """Check if bot has Manage Channels permission"""
        if not self.guild.me.guild_permissions.manage_channels:
            return False, "Manage Channels"
        return True, None
    
    def _should_print_progress(self, current, total):
        """Determine whether to print progress line (every 10th, every 1 if total<10, or last)"""
        if total <= 10:
            return True
        return current == total or current % max(1, total // 10) == 0
    
    async def delete_all_channels(self):
        """Delete all channels in the guild"""
        # Permission pre-check
        has_perm, perm_name = self.check_manage_channels_permission()
        if not has_perm:
            if self.renderer:
                self.renderer.print_error(
                    f"Bot does not have permission to perform this operation.\n"
                    f"Required permission: {perm_name}"
                )
            return 0, len(getattr(self.guild, 'channels', [])), [f"Missing permission: {perm_name}"]
        
        successful = 0
        failed = 0
        failed_reasons = []
        
        # Get all channels (categories and regular channels)
        channels = list(self.guild.channels)
        total = len(channels)
        
        if self.renderer:
            self.renderer.print_info(f"Processing {total} channels...")
            print()
        
        for i, channel in enumerate(channels, 1):
            try:
                await channel.delete()
                successful += 1
                if self.renderer and self._should_print_progress(i, total):
                    self.renderer.print_info(f"[{i}/{total}] Processed")
            except discord.Forbidden:
                failed += 1
                failed_reasons.append(f"{channel.name}: Missing Manage Channels permission")
            except discord.HTTPException as e:
                failed += 1
                failed_reasons.append(f"{channel.name}: {e}")
            except Exception as e:
                failed += 1
                failed_reasons.append(f"{channel.name}: {e}")
            
            # Respect rate limits
            if i < len(channels):
                await asyncio.sleep(0.2)
        
        if self.renderer:
            print()
            self.renderer.print_section_title("RESULT")
            print(f"Successful : {successful}")
            print(f"Failed     : {failed}")
            print()
        
        return successful, failed, failed_reasons
    
    async def create_channel(self, name, channel_type):
        """Create a single channel"""
        # Permission pre-check
        has_perm, perm_name = self.check_manage_channels_permission()
        if not has_perm:
            return False, (
                f"Bot does not have permission to perform this operation.\n"
                f"Required permission: {perm_name}"
            )
        
        # Validate channel name
        if not name or len(name) < 2 or len(name) > 100:
            return False, "Channel name must be between 2-100 characters."
        
        # Validate channel type
        channel_type = channel_type.lower()
        if channel_type not in ['text', 'voice']:
            return False, "Channel type must be 'text' or 'voice'."
        
        try:
            if channel_type == 'text':
                channel = await self.guild.create_text_channel(name)
            else:
                channel = await self.guild.create_voice_channel(name)
            
            return True, f"Successfully created {channel_type} channel: {channel.name}"
        except discord.Forbidden:
            return False, (
                "Bot does not have permission to perform this operation.\n"
                "Required permission: Manage Channels"
            )
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"
        except Exception as e:
            return False, f"Operation failed.\nReason: {e}"
    
    async def create_multiple_channels(self, channel_names):
        """Create multiple channels with progress tracking"""
        # Permission pre-check
        has_perm, perm_name = self.check_manage_channels_permission()
        if not has_perm:
            if self.renderer:
                self.renderer.print_error(
                    f"Bot does not have permission to perform this operation.\n"
                    f"Required permission: {perm_name}"
                )
            return 0, len(channel_names), [f"Missing permission: {perm_name}"]
        
        successful = 0
        failed = 0
        failed_reasons = []
        total = len(channel_names)
        
        if self.renderer:
            self.renderer.print_info(f"Creating {total} channels...")
            print()
        
        for i, name in enumerate(channel_names, 1):
            # Validate channel name
            if not name or len(name) < 2 or len(name) > 100:
                failed += 1
                failed_reasons.append(f"{name}: Invalid name (must be 2-100 characters)")
                continue
            
            try:
                channel = await self.guild.create_text_channel(name)
                successful += 1
                if self.renderer and self._should_print_progress(i, total):
                    self.renderer.print_info(f"[{i}/{total}] Processed")
            except discord.Forbidden:
                failed += 1
                failed_reasons.append(f"{name}: Missing Manage Channels permission")
            except discord.HTTPException as e:
                failed += 1
                failed_reasons.append(f"{name}: {e}")
            except Exception as e:
                failed += 1
                failed_reasons.append(f"{name}: {e}")
            
            # Respect rate limits
            if i < len(channel_names):
                await asyncio.sleep(0.2)
        
        if self.renderer:
            print()
            self.renderer.print_section_title("RESULT")
            print(f"Successful : {successful}")
            print(f"Failed     : {failed}")
            print()
        
        return successful, failed, failed_reasons
    async def purge_messages(self, channel, amount: int):
        """Bulk-delete up to ``amount`` recent messages in ``channel``.

        Returns (deleted_count, error_message_or_None).
        """
        if amount < 1 or amount > 100:
            return 0, "Amount must be between 1 and 100."
        if not channel.permissions_for(self.guild.me).manage_messages:
            return 0, "Bot does not have permission to perform this operation.\nRequired permission: Manage Messages"
        try:
            deleted = await channel.purge(limit=amount)
            return len(deleted), None
        except discord.Forbidden:
            return 0, "Bot does not have permission to perform this operation.\nRequired permission: Manage Messages"
        except discord.HTTPException as e:
            return 0, f"Operation failed.\nReason: {e}"

    async def set_slowmode(self, channel, seconds: int):
        """Set slowmode delay (0-21600 seconds) on a text channel."""
        if seconds < 0 or seconds > 21600:
            return False, "Slowmode must be between 0 and 21600 seconds."
        if not channel.permissions_for(self.guild.me).manage_channels:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Manage Channels"
        try:
            await channel.edit(slowmode_delay=seconds)
            return True, f"Slowmode set to {seconds}s in #{channel.name}"
        except discord.Forbidden:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Manage Channels"
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"

    async def set_lockdown(self, channel, locked: bool):
        """Lock (or unlock) a text channel for @everyone.

        Locking denies Send Messages for the default role; unlocking
        restores it to neutral (None) so category/server defaults apply.
        Returns (success, message).
        """
        if not channel.permissions_for(self.guild.me).manage_channels:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Manage Channels"
        try:
            overwrite = channel.overwrites_for(self.guild.default_role)
            overwrite.send_messages = False if locked else None
            await channel.set_permissions(self.guild.default_role, overwrite=overwrite)
            state = "locked down" if locked else "unlocked"
            return True, f"#{channel.name} has been {state}."
        except discord.Forbidden:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Manage Channels"
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"
