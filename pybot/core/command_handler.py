from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.handlers import MessageHandler
from config import COMMAND_PREFIXES
from pybot.core import logger
from pybot.core.state import command_registry, pending_handlers
from pybot.core.lang_manager import get_string
from pybot import lixdb


SUDO_USERS = []


async def get_owner_id(client: Client):
    me = await client.get_me()
    return me.id

def command(cmd: str, *, allow_sudo=False, description="", usage=""):
    def decorator(func):
        async def wrapper(client: Client, message: Message):
            user_id = message.from_user.id
            session_user = await client.get_me()

            if user_id == session_user.id:
                await func(client, message)
            elif allow_sudo and user_id in SUDO_USERS:
                await func(client, message)
            else:
                return

        command_registry.append({
            "cmd": cmd,
            "allow_sudo": allow_sudo,
            "description": description,
            "usage": usage,
            "handler": wrapper
        })
        pending_handlers.append((cmd, wrapper, allow_sudo))
        return wrapper
    return decorator

def bind_handlers(clients):
    for client in clients:
        for cmd, handler, allow_sudo in pending_handlers:
            cmd_filter = filters.command(cmd, prefixes=COMMAND_PREFIXES)
            client.add_handler(MessageHandler(handler, cmd_filter))

def get_user_lang(message) -> str:
    user_id = message.from_user.id
    return lixdb.get(f"user_lang:{user_id}", str, default="en")

async def lang_reply(message, key: str):
    lang = get_user_lang(message)
    return await message.reply(get_string(lang, key))

async def lang_text_with_format(message, key: str, **kwargs) -> str:
    lang = get_user_lang(message)
    return get_string(lang, key).format(**kwargs)

async def lang_text(message, key: str) -> str:
    lang = get_user_lang(message)
    return get_string(lang, key)


async def setup_commands(client: Client):
    for cmd_info in command_registry:
        cmd = cmd_info["cmd"]
        handler = cmd_info["handler"]
        allow_sudo = cmd_info["allow_sudo"]
        description = cmd_info["description"]
        usage = cmd_info["usage"]

        if allow_sudo:
            SUDO_USERS.append(await get_owner_id(client))

        client.add_handler(MessageHandler(handler, filters.command(cmd, prefixes=COMMAND_PREFIXES)))
        logger.info(f"Command '{cmd}' registered with description: {description} and usage: {usage}")
        
async def setup(client: Client):
    await setup_commands(client)
    bind_handlers([client])
    logger.info("Command handlers and language manager initialized.")

async def reload_commands(client: Client):
    global command_registry, pending_handlers, SUDO_USERS
    command_registry = []
    pending_handlers = []
    SUDO_USERS = []
    await setup_commands(client)
    bind_handlers([client])
    logger.info("Commands reloaded successfully.")