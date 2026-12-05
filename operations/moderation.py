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

    # -- v3: tempban / softban / quarantine -------------------------------
    async def _fetch_member_or_error(self, user_id):
        """Fetch a member; returns (member, error_message_or_None)."""
        try:
            member = await self.guild.fetch_member(int(user_id))
            return member, None
        except (ValueError, TypeError):
            return None, "Invalid user ID."
        except discord.NotFound:
            return None, "Member not found in this server."
        except discord.HTTPException as e:
            return None, f"Error fetching member: {e}"

    async def tempban_user(self, user_id, duration_minutes, reason="No reason given"):
        """Ban a member for ``duration_minutes``; the bot unbans them
        automatically when the timer fires (persisted in SQLite, so it
        survives restarts). Returns (success, message)."""
        import time
        has_perm, perm_name = self.check_ban_permission()
        if not has_perm:
            return False, f"Bot does not have permission to perform this operation.\nRequired permission: {perm_name}"
        if duration_minutes < 1 or duration_minutes > 40320:
            return False, "Duration must be between 1 and 40320 minutes (28 days max)."
        member, error = await self._fetch_member_or_error(user_id)
        if error:
            return False, error
        can_ban, reason_check = await self.can_ban_member(member)
        if not can_ban:
            return False, f"Cannot moderate this member.\nReason: {reason_check}"
        try:
            await member.ban(reason=f"Tempban ({duration_minutes} min): {reason}",
                             delete_message_days=0)
        except discord.Forbidden:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Ban Members"
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"
        timer_store = getattr(self.bot, "timer_store", None)
        if timer_store is not None:
            timer_store.add_timer(
                self.guild.id, member.id, "unban",
                time.time() + duration_minutes * 60, reason)
        return True, (f"Successfully tempbanned {member.name} ({member.id}) "
                      f"for {duration_minutes} minutes")

    async def softban_user(self, user_id, reason="No reason given"):
        """Ban then immediately unban: kicks the member and wipes up to
        7 days of their messages. Returns (success, message)."""
        has_perm, perm_name = self.check_ban_permission()
        if not has_perm:
            return False, f"Bot does not have permission to perform this operation.\nRequired permission: {perm_name}"
        member, error = await self._fetch_member_or_error(user_id)
        if error:
            return False, error
        can_ban, reason_check = await self.can_ban_member(member)
        if not can_ban:
            return False, f"Cannot moderate this member.\nReason: {reason_check}"
        try:
            await member.ban(reason=f"Softban: {reason}", delete_message_days=7)
            await self.guild.unban(member, reason=f"Softban (immediate unban): {reason}")
            return True, f"Successfully softbanned {member.name} ({member.id})"
        except discord.Forbidden:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Ban Members"
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"

    def _quarantine_role(self):
        """The guild's quarantine role: per-guild setting first, then a
        role named 'Quarantined', else None (caller creates it)."""
        store = getattr(self.bot, "guild_settings", None)
        if store is not None:
            role_id = store.quarantine_role_id(self.guild.id)
            if role_id:
                role = self.guild.get_role(role_id)
                if role is not None:
                    return role
        for role in getattr(self.guild, "roles", []):
            if role.name == "Quarantined":
                return role
        return None

    async def quarantine_user(self, member, reason="No reason given"):
        """Strip a member's roles (saved in SQLite) and give them the
        Quarantined role. Returns (success, message)."""
        from bot.checks import check_member_moderatable
        if not self.guild.me.guild_permissions.manage_roles:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Manage Roles"
        ok, why = check_member_moderatable(self.guild, member, "quarantine")
        if not ok:
            return False, f"Cannot moderate this member.\nReason: {why}"
        role = self._quarantine_role()
        if role is None:
            try:
                perms = discord.Permissions(
                    send_messages=False, add_reactions=False,
                    connect=False, speak=False,
                    create_public_threads=False, create_private_threads=False,
                    send_messages_in_threads=False)
                role = await self.guild.create_role(
                    name="Quarantined", permissions=perms,
                    reason="Heaven Moderation System quarantine role")
            except discord.Forbidden:
                return False, "Bot does not have permission to perform this operation.\nRequired permission: Manage Roles"
            except discord.HTTPException as e:
                return False, f"Operation failed.\nReason: {e}"
            store = getattr(self.bot, "guild_settings", None)
            if store is not None:
                store.update_settings(self.guild.id, {"quarantine_role_id": role.id})
        original_ids = [r.id for r in member.roles
                        if r.id != self.guild.default_role.id and r.id != role.id]
        timer_store = getattr(self.bot, "timer_store", None)
        if timer_store is not None:
            timer_store.save_quarantine_roles(self.guild.id, member.id, original_ids)
        try:
            if original_ids:
                await member.remove_roles(
                    *[r for r in member.roles if r.id in original_ids],
                    reason=f"Quarantine: {reason}")
            await member.add_roles(role, reason=f"Quarantine: {reason}")
            return True, (f"{member.name} ({member.id}) is quarantined "
                          f"({len(original_ids)} role(s) saved for restore)")
        except discord.Forbidden:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Manage Roles"
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"

    async def unquarantine_user(self, member):
        """Remove the Quarantined role and restore the member's saved roles."""
        role = self._quarantine_role()
        if role is None or role not in member.roles:
            return False, "That member is not quarantined (no Quarantined role)."
        timer_store = getattr(self.bot, "timer_store", None)
        saved_ids = (timer_store.get_quarantine_roles(self.guild.id, member.id)
                     if timer_store is not None else [])
        try:
            await member.remove_roles(role, reason="Unquarantine")
            restored = []
            for role_id in saved_ids:
                saved = self.guild.get_role(role_id)
                if saved is not None:
                    restored.append(saved)
            if restored:
                await member.add_roles(*restored, reason="Unquarantine: restore roles")
        except discord.Forbidden:
            return False, "Bot does not have permission to perform this operation.\nRequired permission: Manage Roles"
        except discord.HTTPException as e:
            return False, f"Operation failed.\nReason: {e}"
        if timer_store is not None:
            timer_store.clear_quarantine_roles(self.guild.id, member.id)
        return True, (f"{member.name} ({member.id}) is unquarantined "
                      f"({len(restored)} role(s) restored)")
