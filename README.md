# Discord PC Remote Control Bot

A Python-based Discord bot that allows you to securely manage and control your PC remotely through Discord messages. It supports managing multiple PCs, executing PowerShell scripts, and handling file operations directly from any Discord client.

## Features

- **Multi-PC Support**: Run the bot on multiple computers and select which one to control via commands.
- **File Management**: List files, change directories, upload/download files, delete, rename, and change file extensions.
- **Command Execution**: Run PowerShell commands directly on the host machine.
- **Resilience**: Automatically waits for an internet connection on startup and restarts on fatal errors.

## Prerequisites

- Python 3.8+
- A Discord Bot Token (Create an application on the [Discord Developer Portal](https://discord.com/developers/applications))

## Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/v2tofy/Remoti.git
   cd Remoti
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure the Bot Token:**
   Replace the placeholder token in `bot.py` or set the `DISCORD_TOKEN` environment variable on your machine:
   ```python
   TOKEN = os.environ.get("DISCORD_TOKEN", "YOUR_BOT_TOKEN_HERE")
   ```
   *Note: For security reasons, it's highly recommended to use environment variables instead of hardcoding your token.*

4. **Run the bot:**
   ```bash
   python bot.py
   ```

## Commands

- `!pcs` - Show all online PCs running the bot.
- `!select <name>` - Select a PC by its hostname to start sending it commands.
- `!list` - Show files and folders in the current directory.
- `!cd <folder>` - Change directory (use `!cd ..` to go back).
- `!getfile <file>` - Get a file from the current directory.
- `!savefile` - Save an attached file to the current directory.
- `!delete <file>` - Delete a file from the current directory.
- `!open <file>` - Open a file on the PC using its default application.
- `!rename <old> <new>` - Rename a file or change its extension.
- `!changeext <file> <ext>` - Change only the file extension.
- `!ps <command>` - Run a PowerShell command on the PC.

## Security Warning

This bot provides **full access** to the host system. 
- Do not run this bot in public servers.
- Restrict channel access only to trusted users (e.g., in a private server or using Discord role permissions).
- Ensure your bot token is kept secret.
