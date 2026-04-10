import os
import sys
import asyncio
from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.handlers import MessageHandler
from pybot.core.state import clients
from pybot.core.command_handler import command, get_owner_id
from pybot.core.logger import logger
from pybot import lixdb

Seprate_ = lixdb.get("Seprate_")


async def get_log_chat_id(client: Client):
    """Fetch the correct LOG_CHAT_ID based on Seprate_ mode."""
    owner_id = await get_owner_id(client)
    if Seprate_ == True:
        log_chat_id = lixdb.get(f"LOG_CHAT_ID:{owner_id}")
    else:
        log_chat_id = lixdb.get("LOG_CHAT_ID")

    if not log_chat_id:
        logger.warning("⚠️ No log group found in DB to add the bot to.")
        return None

    return int(log_chat_id)

RESTART_FILE = "restart_info.txt"


async def perform_restart():
    """Safely stop all clients and restart the process."""
    logger.info("Initiating bot restart...")

    try:
        log_file = "logs/userbot.log"
        if os.path.exists(log_file):
            with open(log_file, "w") as f:
                f.truncate()
        logger.info("Log file cleared.")

        await asyncio.sleep(1)

        for client in clients:
            await client.stop()
        logger.info("All clients stopped successfully.")

        await asyncio.sleep(1)

        os.execl(sys.executable, sys.executable, *sys.argv)

    except Exception as e:
        logger.error(f"Restart failed: {e}")
        raise


@command("restart", allow_sudo=True, description="Restart the bot", usage=".restart")
async def restart_cmd(client: Client, message: Message):
    """Handle the .restart command."""
    log_chat_id = await get_log_chat_id(client)
    if not log_chat_id:
        return await message.reply("❌ **No log group found. Cannot restart safely.**")

    try:
        msg = await message.reply("🔄 **Preparing to restart...**")

        with open(RESTART_FILE, "w", encoding="utf-8") as f:
            f.write(f"{message.chat.id}\n{msg.id}")
            f.flush()
            os.fsync(f.fileno())

        asyncio.create_task(perform_restart())

    except Exception as e:
        logger.error(f"Restart command failed: {e}")
        await message.reply("❌ **Restart failed!**")


checked_restart = False


async def check_restart(client: Client, message: Message):
    """After restart, edit the original message to confirm success."""
    global checked_restart

    if checked_restart:
        return
    checked_restart = True

    max_attempts = 5
    for attempt in range(max_attempts):
        try:
            if not os.path.exists(RESTART_FILE):
                break

            with open(RESTART_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()
            chat_id, msg_id = int(lines[0].strip()), int(lines[1].strip())

            os.remove(RESTART_FILE)

            await client.edit_message_text(
                chat_id=chat_id,
                message_id=msg_id,
                text="✅ **Bot restarted successfully!**"
            )
            logger.info("Restart confirmation sent.")
            break

        except PermissionError:
            if attempt < max_attempts - 1:
                await asyncio.sleep(1)
                continue
            logger.error("Failed to access restart info after multiple attempts.")

        except Exception as e:
            logger.error(f"Restart confirmation failed: {e}")
            break


async def setup_restart_handler(client: Client):
    """Attach the post-restart confirmation handler to all clients."""
    log_chat_id = await get_log_chat_id(client)
    if not log_chat_id:
        logger.warning("LOG_CHAT_ID not set — restart confirmation handler skipped.")
        return

    for c in clients:
        if log_chat_id in c.dispatcher.groups:
            c.dispatcher.groups[log_chat_id] = [
                h for h in c.dispatcher.groups[log_chat_id]
                if getattr(h.callback, "__name__", None) != "check_restart"
            ]

        c.add_handler(
            MessageHandler(
                callback=check_restart,
                filters=filters.all
            ),
            group=log_chat_id
        )
    logger.info("Restart confirmation handler registered.")
