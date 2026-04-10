from pyrogram import Client
from pyrogram.types import Message
from pybot.core.command_handler import command, command_registry

@command("help", description="Show help for commands", usage=".help [command]", allow_sudo=False)
async def help_cmd(client: Client, message: Message):
    args = message.text.strip().split(maxsplit=1)

    if len(args) == 1:
        help_text = "Available Commands:\n\n"
        for entry in command_registry:
            help_text += f"• `{entry['cmd']}` - {entry['description'] or 'No description'}\n"
        await message.reply(help_text)

    else:
        query = args[1].lower()
        found = None

        for entry in command_registry:
            if query == entry["cmd"]:
                found = entry
                break

        if not found:
            return await message.reply(f"Command `{query}` not found.")

        desc = found["description"] or "No description"
        usage = found["usage"] or f".{found['cmd']}"
        sudo = "Yes" if found["allow_sudo"] else "No"

        help_text = (
            f"ℹ️ Help for `{found['cmd']}`\n\n"
            f"📄 Description: {desc}\n"
            f"📥 Usage: `{usage}`\n"
            f"👤 Sudo: {sudo}"
        )
        await message.reply(help_text)
