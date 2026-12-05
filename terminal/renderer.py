class TerminalRenderer:
    @staticmethod
    def clear_screen():
        print("\033c", end="", flush=True)
        
    @staticmethod
    def print_header(title="HEAVEN MODERATION SYSTEM", subtitle="MODERATION BOT"):
        width = 54
        border = "=" * width
        print(f"+{border}+")
        print(f"|{title.center(width)}|")
        print(f"|{subtitle.center(width)}|")
        print(f"+{border}+")
        
    @staticmethod
    def print_status(status, servers):
        width = 54
        print(f"|  Status  : {status.ljust(width - 13)}|")
        print(f"|  Servers : {str(servers).ljust(width - 13)}|")
        print(f"+{'=' * width}+")
        
    @staticmethod
    def print_server_header(server_name):
        width = 54
        border = "=" * width
        print(f"+{border}+")
        print(f"|  SERVER: {server_name.ljust(width - 11)}|")
        print(f"+{border}+")
        
    @staticmethod
    def print_server_info(members, channels, roles):
        width = 54
        print(f"|  Members  : {str(members).ljust(width - 15)}|")
        print(f"|  Channels : {str(channels).ljust(width - 15)}|")
        print(f"|  Roles    : {str(roles).ljust(width - 15)}|")
        print(f"+{'=' * width}+")
        
    @staticmethod
    def print_section_title(title):
        print(f"\n{title}\n")
        
    @staticmethod
    def print_server_list(guilds):
        for i, guild in enumerate(guilds, 1):
            member_count = guild.member_count
            print(f"[{i}] {guild.name}")
            print(f"    Members: {member_count}\n")
        print("[0] Exit\n")
        
    @staticmethod
    def print_operations_menu():
        print("[1] Moderation")
        print("[2] Server Management")
        print("[3] AutoMod Status")
        print("[4] Warnings")
        print("[5] Server Information")
        print("[6] Settings")
        print()
        print("[B] Back")
        print("[0] Exit\n")
        
    @staticmethod
    def print_prompt():
        print("Select > ", end="", flush=True)
        
    @staticmethod
    def print_error(message):
        print(f"\n[!] {message}\n")
        
    @staticmethod
    def print_info(message):
        print(f"\n{message}\n")
        
    @staticmethod
    def print_startup_status():
        print("Starting Heaven Moderation System...\n")
        
    @staticmethod
    def print_success(message):
        print(f"[OK] {message}")
        
    @staticmethod
    def print_press_enter():
        print("\nPress ENTER to continue...")
