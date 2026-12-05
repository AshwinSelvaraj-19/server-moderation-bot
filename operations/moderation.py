import discord
from datetime import datetime, timedelta

from bot.checks import check_guild_permission, check_member_moderatable


class ModerationOperations:
    def __init__(self, bot, guild):
        self.bot = bot
        self.guild = guild
        self.renderer = None  # Will be set by menu handler

    def set_renderer(self, renderer):
        self.renderer = renderer

    # Permission pre-checks (before fetching members).
    # Delegated to bot.checks — the same helpers the slash commands use.
    def check_ban_permission(self):
        """Check if bot has Ban Members permission"""
        return check_guild_permission(self.guild, "ban_members")

    def check_kick_permission(self):
        """Check if bot has Kick Members permission"""
        return check_guild_permission(self.guild, "kick_members")

    def check_timeout_permission(self):
        """Check if bot has Moderate Members permission"""
        return check_guild_permission(self.guild, "moderate_members")

    async def can_ban_member(self, member):
        """Check if bot can ban the given member (role hierarchy only, assumes permission already checked)"""
        return check_member_moderatable(self.guild, member, "ban")

    async def can_kick_member(self, member):
        """Check if bot can kick the given member (role hierarchy only)"""
        return check_member_moderatable(self.guild, member, "kick")

    async def can_timeout_member(self, member):
        """Check if bot can timeout the given member (role hierarchy only)"""
        return check_member_moderatable(self.guild, member, "timeout")
    
    async def ban_user(self, user_id, reason):
        """Ban a user from the guild"""
        # Permission pre-check
        has_perm, perm_name = self.check_ban_permission()
        if not has_perm:
            return False, f"Bot does not have permission to perform this operation.\nRequired permission: {perm_name}"
        
        try:
            member = await self.guild.fetch_member(user_id)
        except discord.NotFound:
            return False, "Member not found in this server."
        except discord.HTTPException as e:
            return False, f"Error fetching member: {e}"
        except Exception as e:
            return False, f"Unexpected error fetching member: {e}"
        
        can_ban, reason_check = await self.can_ban_member(member)
        if not can_ban:
            return False, f"Cannot moderate this member.\nReason: {reason_check}"
        
        try:
            await member.ban(reason=reason, delete_message_days=0)
            return True, f"Successfully banned {member.name} ({member.id})"
        except discord.Forbidden:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Ban Members"
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"
        except Exception as e:
            return False, f"Operation failed.\nReason: {e}"
    
    async def kick_user(self, user_id, reason):
        """Kick a user from the guild"""
        # Permission pre-check
        has_perm, perm_name = self.check_kick_permission()
        if not has_perm:
            return False, f"Bot does not have permission to perform this operation.\nRequired permission: {perm_name}"
        
        try:
            member = await self.guild.fetch_member(user_id)
        except discord.NotFound:
            return False, "Member not found in this server."
        except discord.HTTPException as e:
            return False, f"Error fetching member: {e}"
        except Exception as e:
            return False, f"Unexpected error fetching member: {e}"
        
        can_kick, reason_check = await self.can_kick_member(member)
        if not can_kick:
            return False, f"Cannot moderate this member.\nReason: {reason_check}"
        
        try:
            await member.kick(reason=reason)
            return True, f"Successfully kicked {member.name} ({member.id})"
        except discord.Forbidden:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Kick Members"
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"
        except Exception as e:
            return False, f"Operation failed.\nReason: {e}"
    
    async def timeout_user(self, user_id, duration_minutes, reason):
        """Timeout a user for a specified duration"""
        # Permission pre-check
        has_perm, perm_name = self.check_timeout_permission()
        if not has_perm:
            return False, f"Bot does not have permission to perform this operation.\nRequired permission: {perm_name}"
        
        try:
            member = await self.guild.fetch_member(user_id)
        except discord.NotFound:
            return False, "Member not found in this server."
        except discord.HTTPException as e:
            return False, f"Error fetching member: {e}"
        except Exception as e:
            return False, f"Unexpected error fetching member: {e}"
        
        can_timeout, reason_check = await self.can_timeout_member(member)
        if not can_timeout:
            return False, f"Cannot moderate this member.\nReason: {reason_check}"
        
        # Validate duration (Discord allows up to 28 days)
        if duration_minutes <= 0:
            return False, "Duration must be positive."
        if duration_minutes > 40320:  # 28 days in minutes
            return False, "Duration cannot exceed 28 days."
        
        try:
            duration = timedelta(minutes=duration_minutes)
            await member.timeout(duration, reason=reason)
            return True, f"Successfully timed out {member.name} ({member.id}) for {duration_minutes} minutes"
        except discord.Forbidden:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Moderate Members"
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"
        except Exception as e:
            return False, f"Operation failed.\nReason: {e}"
    
    async def remove_timeout(self, user_id):
        """Remove timeout from a user"""
        # Permission pre-check
        has_perm, perm_name = self.check_timeout_permission()
        if not has_perm:
            return False, f"Bot does not have permission to perform this operation.\nRequired permission: {perm_name}"
        
        try:
            member = await self.guild.fetch_member(user_id)
        except discord.NotFound:
            return False, "Member not found in this server."
        except discord.HTTPException as e:
            return False, f"Error fetching member: {e}"
        except Exception as e:
            return False, f"Unexpected error fetching member: {e}"
        
        can_timeout, reason_check = await self.can_timeout_member(member)
        if not can_timeout:
            return False, f"Cannot moderate this member.\nReason: {reason_check}"
        
        try:
            await member.timeout(None, reason="Timeout removed by moderator")
            return True, f"Successfully removed timeout from {member.name} ({member.id})"
        except discord.Forbidden:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Moderate Members"
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"
        except Exception as e:
            return False, f"Operation failed.\nReason: {e}"
    
    async def get_eligible_members_for_ban(self):
        """Get members eligible for mass ban (excluding protected members)"""
        # Permission pre-check
        has_perm, _ = self.check_ban_permission()
        if not has_perm:
            return [], []
        
        eligible = []
        skipped = []
        
        for member in self.guild.members:
            can_ban, reason = await self.can_ban_member(member)
            if can_ban:
                eligible.append(member)
            else:
                skipped.append((member, reason))
        
        return eligible, skipped
    
    async def get_eligible_members_for_kick(self):
        """Get members eligible for mass kick (excluding protected members)"""
        # Permission pre-check
        has_perm, _ = self.check_kick_permission()
        if not has_perm:
            return [], []
        
        eligible = []
        skipped = []
        
        for member in self.guild.members:
            can_kick, reason = await self.can_kick_member(member)
            if can_kick:
                eligible.append(member)
            else:
                skipped.append((member, reason))
        
        return eligible, skipped
    
    def _should_print_progress(self, current, total):
        """Determine whether to print progress line (every 10th, every 1 if total<10, or last)"""
        if total <= 10:
            return True
        return current == total or current % max(1, total // 10) == 0
    
    async def mass_ban_members(self, eligible_members):
        """Ban multiple members with progress tracking"""
        # Permission pre-check
        has_perm, perm_name = self.check_ban_permission()
        if not has_perm:
            if self.renderer:
                self.renderer.print_error(
                    f"Bot does not have permission to perform this operation.\n"
                    f"Required permission: {perm_name}"
                )
            return 0, len(eligible_members), [f"Missing permission: {perm_name}"]
        
        successful = 0
        failed = 0
        skipped = 0
        failed_reasons = []
        total = len(eligible_members)
        
        if self.renderer:
            self.renderer.print_info(f"Processing {total} eligible members...")
            print()
        
        for i, member in enumerate(eligible_members, 1):
            try:
                await member.ban(reason="Mass ban operation", delete_message_days=0)
                successful += 1
                if self.renderer and self._should_print_progress(i, total):
                    self.renderer.print_info(f"[{i}/{total}] Processed")
            except discord.Forbidden:
                failed += 1
                failed_reasons.append(f"{member.name}: Missing Ban Members permission")
            except discord.HTTPException as e:
                failed += 1
                failed_reasons.append(f"{member.name}: {e}")
            except Exception as e:
                failed += 1
                failed_reasons.append(f"{member.name}: {e}")
            
            # Respect rate limits - small delay between operations
            if i < len(eligible_members):
                import asyncio
                await asyncio.sleep(0.1)
        
        if self.renderer:
            print()
            self.renderer.print_section_title("RESULT")
            print(f"Successful : {successful}")
            print(f"Skipped    : {skipped}")
            print(f"Failed     : {failed}")
            print()
        
        return successful, failed, failed_reasons
    
    async def mass_kick_members(self, eligible_members):
        """Kick multiple members with progress tracking"""
        # Permission pre-check
        has_perm, perm_name = self.check_kick_permission()
        if not has_perm:
            if self.renderer:
                self.renderer.print_error(
                    f"Bot does not have permission to perform this operation.\n"
                    f"Required permission: {perm_name}"
                )
            return 0, len(eligible_members), [f"Missing permission: {perm_name}"]
        
        successful = 0
        failed = 0
        skipped = 0
        failed_reasons = []
        total = len(eligible_members)
        
        if self.renderer:
            self.renderer.print_info(f"Processing {total} eligible members...")
            print()
        
        for i, member in enumerate(eligible_members, 1):
            try:
                await member.kick(reason="Mass kick operation")
                successful += 1
                if self.renderer and self._should_print_progress(i, total):
                    self.renderer.print_info(f"[{i}/{total}] Processed")
            except discord.Forbidden:
                failed += 1
                failed_reasons.append(f"{member.name}: Missing Kick Members permission")
            except discord.HTTPException as e:
                failed += 1
                failed_reasons.append(f"{member.name}: {e}")
            except Exception as e:
                failed += 1
                failed_reasons.append(f"{member.name}: {e}")
            
            # Respect rate limits - small delay between operations
            if i < len(eligible_members):
                import asyncio
                await asyncio.sleep(0.1)
        
        if self.renderer:
            print()
            self.renderer.print_section_title("RESULT")
            print(f"Successful : {successful}")
            print(f"Skipped    : {skipped}")
            print(f"Failed     : {failed}")
            print()
        
        return successful, failed, failed_reasons
    async def unban_user(self, user_id, reason="No reason given"):
        """Unban a user by ID (they need not be in the guild)."""
        has_perm, perm_name = self.check_ban_permission()
        if not has_perm:
            return False, f"Bot does not have permission to perform this operation.\nRequired permission: {perm_name}"
        try:
            user = await self.bot.fetch_user(int(user_id))
        except (ValueError, TypeError):
            return False, "Invalid user ID."
        except discord.NotFound:
            return False, "User not found."
        except discord.HTTPException as e:
            return False, f"Error fetching user: {e}"
        try:
            await self.guild.unban(user, reason=reason)
            return True, f"Successfully unbanned {user.name} ({user.id})"
        except discord.NotFound:
            return False, "That user is not banned in this server."
        except discord.Forbidden:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Ban Members"
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"
