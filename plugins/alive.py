from pyrogram import Client
from pyrogram.types import Message
from pybot.core.command_handler import command, lang_reply

@command("alive", allow_sudo=True, description="Check if bot is alive", usage=".alive")
async def alive_cmd(client: Client, message: Message):
    return await lang_reply(message, "alive")


@command("ping", allow_sudo=True, description="Check bot ping", usage=".ping")
async def alive_cmd(client: Client, message: Message):
    return await lang_reply(message, "ping")