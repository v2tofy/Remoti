import discord
from discord.ext import commands
import os
import socket
import subprocess
import time
import sys
from dotenv import load_dotenv

load_dotenv() # Loads variables from .env file into the environment

# Replace "YOUR_BOT_TOKEN_HERE" with your actual Discord bot token
TOKEN = os.environ.get("DISCORD_TOKEN", "YOUR_BOT_TOKEN_HERE")

# Set up intents to read message content
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

# Keep track of the bot's current folder and PC name
current_directory = os.getcwd()
PC_NAME = socket.gethostname()

# By default, when a PC starts, it is NOT selected so multiple bots don't conflict
is_selected = False

# A check that ensures only the selected PC runs the file commands
def check_if_selected():
    async def predicate(ctx):
        return is_selected
    return commands.check(predicate)

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user}!')
    print(f'Current directory: {current_directory}')
    print(f'This PC Name is: {PC_NAME}')
    print('Bot is ready. Multi-PC mode enabled.')
    
    # Send a message to the server announcing this PC is online
    for guild in bot.guilds:
        channel = guild.system_channel
        if not channel or not channel.permissions_for(guild.me).send_messages:
            # Fallback to the first text channel we can send messages to
            for text_channel in guild.text_channels:
                if text_channel.permissions_for(guild.me).send_messages:
                    channel = text_channel
                    break
                    
        if channel:
            try:
                await channel.send(f"🟢 **PC Online**: `{PC_NAME}` has started! Type `!select {PC_NAME}` to control it.")
            except Exception as e:
                print(f"Failed to send online message: {e}")

    print('Commands:')
    print('  !pcs            - Show all online PCs')
    print('  !select <name>  - Select a PC by name to start sending it commands')
    print('  !list           - Show files and folders in the current directory')
    print('  !cd <folder>    - Change directory (use !cd .. to go back)')
    print('  !getfile <file> - Get a file from the current directory')
    print('  !savefile       - Save an attached file to the current directory')
    print('  !delete <file>  - Delete a file from the current directory')
    print('  !open <file>    - Open a file on the PC')
    print('  !rename <old> <new> - Rename a file or change its extension')
    print('  !changeext <file> <ext> - Change only the file extension')
    print('  !ps <command>   - Run a PowerShell command on the PC')

@bot.event
async def on_command_error(ctx, error):
    """Global error handler to prevent crashes and provide useful feedback."""
    # Ignore errors caused by commands running on unselected PCs
    if isinstance(error, commands.CheckFailure):
        return
        
    # Ignore command not found errors (so it doesn't spam if someone types !hello)
    if isinstance(error, commands.CommandNotFound):
        return
        
    # Handle missing arguments gracefully
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"⚠️ **Missing Argument**: You forgot to provide `{error.param.name}`.\nType `!help {ctx.command.name}` to see how to use it.")
        return
        
    if isinstance(error, commands.BadArgument):
        await ctx.send("⚠️ **Invalid Argument**: Please check your command format.")
        return

    # Catch API connection issues or other generic errors
    print(f"Unhandled Command Error: {error}")
    
    # Only the selected PC should reply with the error
    if is_selected:
        await ctx.send(f"❌ **An error occurred**: `{str(error)}`")

@bot.command()
async def pcs(ctx):
    """Shows all online PCs running this bot."""
    await ctx.send(f"🖥️ PC is online: `{PC_NAME}`")

@bot.command()
async def select(ctx, name: str):
    """Selects a specific PC to run commands on."""
    global is_selected
    if name.lower() == PC_NAME.lower():
        is_selected = True
        await ctx.send(f"✅ Selected PC: `{PC_NAME}`. It will now respond to your file commands.")
    else:
        is_selected = False

@bot.command(name='list')
@check_if_selected()
async def list_files(ctx):
    """Lists all files and folders in the bot's current directory."""
    try:
        items = os.listdir(current_directory)
        if not items:
            await ctx.send(f"The folder `{current_directory}` is empty.")
            return
            
        # Separate folders and files for better formatting
        folders = []
        files = []
        for item in items:
            item_path = os.path.join(current_directory, item)
            if os.path.isdir(item_path):
                folders.append(f"📁 {item}")
            else:
                files.append(f"📄 {item}")
                
        # Combine them (folders first)
        output = "\n".join(folders + files)
        
        # Discord messages have a 2000 character limit
        if len(output) > 1900:
            output = output[:1900] + "\n... (list truncated)"
            
        await ctx.send(f"**Contents of `{current_directory}`:**\n```text\n{output}\n```")
    except PermissionError:
        await ctx.send(f"❌ **Access Denied**: Do not have permission to view `{current_directory}`.")
    except Exception as e:
        await ctx.send(f"❌ **Failed to list directory**: {e}")

@bot.command()
@check_if_selected()
async def cd(ctx, *, path: str):
    """Changes the bot's current directory. Use '..' to go back one folder."""
    global current_directory
    
    try:
        # Handle '..' to go up one level
        if path == '..':
            new_dir = os.path.dirname(current_directory)
        else:
            # Support both absolute paths (e.g. C:\Users) and relative paths
            if os.path.isabs(path):
                new_dir = path
            else:
                new_dir = os.path.join(current_directory, path)
                
        # Normalize the path (resolves any extra ../ or ./)
        new_dir = os.path.abspath(new_dir)
        
        if os.path.exists(new_dir) and os.path.isdir(new_dir):
            current_directory = new_dir
            await ctx.send(f"Changed directory to: `{current_directory}`")
        else:
            await ctx.send(f"❌ **Folder not found**: `{path}`")
    except PermissionError:
         await ctx.send(f"❌ **Access Denied**: Do not have permission to access `{path}`.")
    except Exception as e:
        await ctx.send(f"❌ **Error changing directory**: {e}")

@bot.command()
@check_if_selected()
async def getfile(ctx, *, filename: str):
    """Sends a file from the bot's current folder to the Discord channel."""
    safe_filename = os.path.basename(filename)
    file_path = os.path.join(current_directory, safe_filename)
    
    if os.path.exists(file_path) and os.path.isfile(file_path):
        try:
            # Check file size (Discord has a 25MB limit for most users)
            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
            if file_size_mb > 25:
                await ctx.send(f"❌ **File too large**: `{safe_filename}` is {file_size_mb:.1f}MB. Discord's limit is 25MB.")
                return
                
            await ctx.send(file=discord.File(file_path))
        except discord.errors.HTTPException as e:
            await ctx.send(f"❌ **Discord API Error**: The file might be too large or blocked by Discord. ({e.status})")
        except PermissionError:
            await ctx.send(f"❌ **Access Denied**: Cannot read file `{safe_filename}`.")
        except Exception as e:
            await ctx.send(f"❌ **Failed to upload file**: {e}")
    else:
        await ctx.send(f"❌ **File not found**: `{safe_filename}` does not exist in `{current_directory}`.")

@bot.command()
@check_if_selected()
async def savefile(ctx):
    """Downloads an attached file from Discord to the bot's current folder."""
    if not ctx.message.attachments:
        await ctx.send("⚠️ **Missing Attachment**: Please attach a file and type `!savefile` in the same message.")
        return

    for attachment in ctx.message.attachments:
        safe_filename = os.path.basename(attachment.filename)
        file_path = os.path.join(current_directory, safe_filename)
        
        try:
            await attachment.save(file_path)
            await ctx.send(f"✅ **Successfully saved** `{safe_filename}` to `{current_directory}`.")
        except PermissionError:
            await ctx.send(f"❌ **Access Denied**: Cannot save `{safe_filename}` here. Try using `!cd` to another folder.")
        except Exception as e:
            await ctx.send(f"❌ **Failed to save** `{safe_filename}`: {e}")

@bot.command()
@check_if_selected()
async def delete(ctx, *, filename: str):
    """Deletes a file from the bot's current directory."""
    safe_filename = os.path.basename(filename)
    file_path = os.path.join(current_directory, safe_filename)
    
    if os.path.exists(file_path) and os.path.isfile(file_path):
        try:
            os.remove(file_path)
            await ctx.send(f"🗑️ **Deleted** `{safe_filename}`.")
        except PermissionError:
            await ctx.send(f"❌ **Access Denied**: The file `{safe_filename}` is currently in use or protected.")
        except Exception as e:
            await ctx.send(f"❌ **Failed to delete** `{safe_filename}`: {e}")
    else:
        await ctx.send(f"❌ **File not found**: `{safe_filename}`.")

@bot.command()
@check_if_selected()
async def open(ctx, *, filename: str):
    """Opens a file on the PC using its default application."""
    safe_filename = os.path.basename(filename)
    file_path = os.path.join(current_directory, safe_filename)
    
    if os.path.exists(file_path) and os.path.isfile(file_path):
        try:
            # os.startfile is specifically for Windows
            if os.name == 'nt':
                os.startfile(file_path)
                await ctx.send(f"🚀 **Opened** `{safe_filename}` on the PC.")
            else:
                await ctx.send("⚠️ The `!open` command is only supported on Windows PCs.")
        except Exception as e:
            await ctx.send(f"❌ **Failed to open** `{safe_filename}`: {e}")
    else:
        await ctx.send(f"❌ **File not found**: `{safe_filename}`.")

@bot.command()
@check_if_selected()
async def rename(ctx, old_name: str, new_name: str):
    """Renames a file or changes its extension."""
    safe_old = os.path.basename(old_name)
    safe_new = os.path.basename(new_name)
    
    old_path = os.path.join(current_directory, safe_old)
    new_path = os.path.join(current_directory, safe_new)
    
    if os.path.exists(old_path) and os.path.isfile(old_path):
        try:
            os.rename(old_path, new_path)
            await ctx.send(f"📝 **Renamed** `{safe_old}` to `{safe_new}`.")
        except PermissionError:
            await ctx.send(f"❌ **Access Denied**: Cannot rename `{safe_old}`. It might be open in another program.")
        except Exception as e:
            await ctx.send(f"❌ **Failed to rename**: {e}")
    else:
        await ctx.send(f"❌ **File not found**: `{safe_old}`.")

@bot.command()
@check_if_selected()
async def changeext(ctx, filename: str, new_ext: str):
    """Changes the extension of a file (e.g., !changeext image.jpg png)."""
    safe_filename = os.path.basename(filename)
    old_path = os.path.join(current_directory, safe_filename)
    
    if os.path.exists(old_path) and os.path.isfile(old_path):
        # Remove leading dot if user provided one
        if new_ext.startswith('.'):
            new_ext = new_ext[1:]
            
        base_name = os.path.splitext(safe_filename)[0]
        new_filename = f"{base_name}.{new_ext}"
        new_path = os.path.join(current_directory, new_filename)
        
        try:
            os.rename(old_path, new_path)
            await ctx.send(f"📝 **Changed extension**: `{safe_filename}` is now `{new_filename}`.")
        except PermissionError:
            await ctx.send(f"❌ **Access Denied**: Cannot rename `{safe_filename}`.")
        except Exception as e:
            await ctx.send(f"❌ **Failed to change extension**: {e}")
    else:
        await ctx.send(f"❌ **File not found**: `{safe_filename}`.")

@bot.command(name='ps', aliases=['powershell'])
@check_if_selected()
async def run_powershell(ctx, *, command: str):
    """Runs a PowerShell command on the PC and returns the output."""
    async with ctx.typing():
        try:
            # Run PowerShell command with NoProfile in the current active directory
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", command],
                capture_output=True,
                text=True,
                cwd=current_directory,
                timeout=30  # 30-second timeout to avoid hanging indefinitely
            )
            
            output = ""
            if result.stdout:
                output += result.stdout
            if result.stderr:
                if output:
                    output += "\n"
                output += f"--- Error Output ---\n{result.stderr}"
                
            if not output.strip():
                await ctx.send("✅ Command executed successfully with no output.")
                return
                
            # Handle Discord 2000 character limit gracefully
            if len(output) > 1900:
                truncated_output = output[:1800] + "\n... (output truncated, full log attached)"
                await ctx.send(f"⚠️ **Output too long, sending full log as file**:\n```text\n{truncated_output}\n```")
                
                temp_filename = "ps_output.txt"
                with open(temp_filename, "w", encoding="utf-8") as f:
                    f.write(output)
                await ctx.send(file=discord.File(temp_filename))
                os.remove(temp_filename)
            else:
                await ctx.send(f"```text\n{output}\n```")
                
        except subprocess.TimeoutExpired:
            await ctx.send("❌ **Timeout Error**: The command took longer than 30 seconds to execute.")
        except Exception as e:
            await ctx.send(f"❌ **Failed to run command**: {e}")

def wait_for_internet():
    print("Checking internet connection...")
    while True:
        try:
            # Try to connect to a reliable server (Cloudflare DNS)
            socket.create_connection(("1.1.1.1", 53), timeout=5)
            print("Internet connection is active.")
            break
        except OSError:
            print("No internet connection. Retrying in 10 seconds...")
            time.sleep(10)

if __name__ == '__main__':
    wait_for_internet()
    try:
        bot.run(TOKEN)
    except Exception as e:
        print(f"Bot encountered an error: {e}")
        print("Restarting script in 10 seconds to retry connection...")
        time.sleep(10)
        if getattr(sys, 'frozen', False):
            os.execv(sys.executable, [sys.executable] + sys.argv[1:])
        else:
            os.execv(sys.executable, [sys.executable] + sys.argv)
