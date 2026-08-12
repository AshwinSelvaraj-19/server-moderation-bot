# PhoenixGuard

A lightweight Discord moderation bot operated entirely through the terminal/CLI.

## Phase 1 Features

- Discord bot connection and authentication
- Server/guild detection and display
- Terminal-based server selection interface
- Server operation menu (placeholder for Phase 2)
- Navigation between server list and server menus
- Graceful shutdown handling
      
## Installation

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure your Discord bot token:
```bash
cp .env.example .env
```

4. Edit `.env` and add your Discord bot token:
```
DISCORD_BOT_TOKEN=your_actual_bot_token_here
```

## Getting a Discord Bot Token

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Go to the "Bot" section
4. Click "Add Bot"
5. Copy the token and paste it into your `.env` file
6. Enable the following bot intents:
   - Server Members Intent
   - Message Content Intent (optional, for future phases)

## Running the Bot

```bash
python main.py
```

## Usage

1. The bot will connect to Discord and display available servers
2. Press ENTER to continue to the server selection screen
3. Select a server by entering its number
4. Navigate the server operation menu
5. Use `B` to go back to the server list
6. Use `0` to exit the application

## Project Structure

```
phoenixguard/
├── main.py                 # Entry point
├── .env                    # Configuration (create from .env.example)
├── .env.example            # Configuration template
├── .gitignore              # Git ignore rules
├── requirements.txt        # Python dependencies
├── README.md              # This file
│
├── bot/
│   ├── __init__.py
│   └── client.py          # Discord bot client
│
├── terminal/
│   ├── __init__.py
│   ├── app.py             # Terminal application logic
│   ├── menus.py           # Menu navigation logic
│   └── renderer.py        # Terminal UI rendering
│
└── config/
    ├── __init__.py
    └── settings.py        # Configuration management
```

## Error Handling

The bot handles common errors gracefully:
- Missing `.env` file
- Invalid or missing Discord token
- Discord connection failures
- No available servers
- Invalid menu input
- Keyboard interrupts (Ctrl+C)

## Requirements

- Python 3.12+
- discord.py 2.3.0+
- python-dotenv 1.0.0+

## Phase 2 (Not Yet Implemented)

The following features are planned for Phase 2:
- Moderation actions (ban, kick, timeout, warn)
- Server management operations
- AutoMod configuration
- User management
- Server information display

## License

This project is provided as-is for educational purposes.
