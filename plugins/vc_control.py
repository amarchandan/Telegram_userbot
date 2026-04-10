from webbrowser import get
from pyrogram import Client
from pyrogram.types import Message
from pybot import lixdb
from pybot.core.logger import logger
from pybot.core.command_handler import command
from pybot.core.vc_monitor import poll_voice_chat, VC_STATE
import asyncio

monitor_tasks = {}

@command("vcstart", description="Start monitoring VC in this chat", usage=".vcstart")
async def vcstart(client: Client, message: Message):
    chat_id = message.chat.id
    if chat_id in monitor_tasks:
        return await message.reply("Already monitoring VC here.")
    loop = asyncio.get_running_loop()
    task = loop.create_task(poll_voice_chat(client, chat_id))
    monitor_tasks[chat_id] = task
    lixdb.set(f"vc_monitoring_chats:{chat_id}", {})
    logger.info(f"VC monitoring started for chat {chat_id}")
    await message.reply("✅ VC monitoring started.")


@command("vcstats", description="Show VC current stats", usage=".vcstats")
async def vcstats(client: Client, message: Message):
    state = lixdb.get(f"vc_monitoring_chats:{message.chat.id}", default={})
    if not state:
        return await message.reply("No VC data. Use .vcstart first.")
    lines = [f"👤 {len(state)} participants"]
    for uid, s in state.items():
        lines.append(f"{uid}: muted={s['muted']}, speaking={s['speaking']}")
    await message.reply("\n".join(lines))

@command("vcstop", description="Stop monitoring VC in this chat", usage=".vcstop")
async def vcstop(client: Client, message: Message):
    chat_id = message.chat.id
    if chat_id not in monitor_tasks:
        return await message.reply("Not monitoring VC here.")
    monitor_tasks[chat_id].cancel()
    del monitor_tasks[chat_id]
    lixdb.delete(f"vc_monitoring_chats:{chat_id}")
    await message.reply("✅ VC monitoring stopped.")
    logger.info(f"VC monitoring stopped for chat {chat_id}")

@command("vcstatus", description="Check if VC monitoring is active", usage=".vcstatus")
async def vcstatus(client: Client, message: Message):
    chat_id = message.chat.id
    get_info = lixdb.get(f"vc_monitoring_chats:{chat_id}", default={})
    if chat_id in get_info:
        await message.reply("VC monitoring is active.")
    else:
        await message.reply("VC monitoring is not active in this chat.")
        
@command("vclist", description="List all active VC monitoring chats", usage=".vclist")
async def vclist(client: Client, message: Message):
    get_list = lixdb.get("vc_monitoring_chats", default=[])
    if not get_list:
        return await message.reply("No active VC monitoring chats.")
    chat_ids = "\n".join(str(chat_id) for chat_id in get_list)
    await message.reply(f"Active VC monitoring chats:\n{chat_ids}")

@command("vcclear", description="Clear VC state for this chat", usage=".vcclear")
async def vcclear(client: Client, message: Message):
    chat_id = message.chat.id
    if chat_id not in VC_STATE:
        return await message.reply("No VC state to clear.")
    VC_STATE.pop(chat_id, None)
    await message.reply("✅ VC state cleared for this chat.")
    logger.info(f"VC state cleared for chat {chat_id}")

@command("vcstopall", description="Stop monitoring VC in all chats", usage=".vcstopall")
async def vcstopall(client: Client, message: Message):
    for chat_id, task in monitor_tasks.items():
        task.cancel()
        VC_STATE.pop(chat_id, None)
    monitor_tasks.clear()
    await message.reply("✅ VC monitoring stopped for all chats.")
    logger.info("VC monitoring stopped for all chats.")

@command("vcstartall", description="Start monitoring VC in all chats", usage=".vcstartall")
async def vcstartall(client: Client, message: Message):
    for chat_id in monitor_tasks.keys():
        await message.reply(f"VC monitoring is already active in chat {chat_id}.")
    await message.reply("✅ VC monitoring started for all chats.")
    for chat_id in monitor_tasks.keys():
        loop = asyncio.get_running_loop()
        task = loop.create_task(poll_voice_chat(client, chat_id))
        monitor_tasks[chat_id] = task
        logger.info(f"VC monitoring started for chat {chat_id}")

@command("vcmuteinfo", description="Show mute/speak status of a user", usage=".vcmuteinfo <user_id>")
async def vc_user(client: Client, message: Message):
    parts = message.text.strip().split()
    if len(parts) < 2 or not parts[1].isdigit():
        return await message.reply("Usage: .vcmuteinfo <user_id>")

    uid = int(parts[1])
    state = VC_STATE.get(message.chat.id, {}).get(uid)
    if state is None:
        return await message.reply("User not in VC or monitoring not started.")
    await message.reply(f"User {uid}: muted={state['muted']}, speaking={state['speaking']}")
