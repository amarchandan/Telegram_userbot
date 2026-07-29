import re, os
import asyncio
from random import randint
from pybot import lixdb
from pybot.core.logger import logger
from pybot.core.command_handler import get_owner_id
from pyrogram import Client, raw
from pyrogram.errors import FloodWait, RPCError, UserAlreadyParticipant
from pyrogram.raw.functions.contacts import Unblock
from pybot.core.state import privileges

Seprate_ = lixdb.get("Seprate_")

async def setup_logs_group(client: Client):
    owner_id = await get_owner_id(client)
    key_sep = f"LOG_CHAT_ID:{owner_id}"
    key = "LOG_CHAT_ID"
    invite_key_sep = f"LOG_INVITE_LINK:{owner_id}"
    invite_key = "LOG_INVITE_LINK"

    if Seprate_ == True:
        key = f"LOG_CHAT_ID:{owner_id}"
        invite_key = f"LOG_INVITE_LINK:{owner_id}"
    else:
        key = "LOG_CHAT_ID"
        invite_key = "LOG_INVITE_LINK"

    # If log group already exists, return
    if lixdb.exists(key):
        logger.info(f"[LOG] Log group already exists: {lixdb.get(key)}")
        return

    logger.info(f"[LOG] Creating log group...")

    try:
        # Create a private log supergroup
        result = await client.invoke(
            raw.functions.channels.CreateChannel(
                title="Userbot1 Private Log",
                about="Private log group for userbot",
                megagroup=True,
                broadcast=False
            )
        )
        chat_id = int(f"-100{result.chats[0].id}")
        lixdb.set(key, chat_id)
        logger.info(f"[LOG] Saved Chat ID: {chat_id}")

        try:
            # Export a permanent invite link
            exported = await client.invoke(
                raw.functions.messages.ExportChatInvite(
                    peer=await client.resolve_peer(chat_id),
                    legacy_revoke_permanent=False
                )
            )
            invite_link = exported.link
            lixdb.set(invite_key, invite_link)
            logger.info(f"[LOG] Saved invite link: {invite_link}")

            await client.send_message(chat_id, "✅ This is your private log group.")
            logger.info("[LOG] Created log group successfully!")

        except FloodWait as e:
            logger.error(f"[ERROR] FloodWait while exporting invite link for {owner_id}: Sleep {e.value}s.")
        except Exception as e:
            logger.error(f"[ERROR] Failed to export invite link for {owner_id}: {e}")

    except FloodWait as e:
        logger.error(f"[ERROR] FloodWait while creating log group for {owner_id}: Sleep {e.value}s.")
    except Exception as e:
        logger.error(f"[ERROR] Log group creation failed for {owner_id}: {e}")


async def validate_username(username: str) -> bool:
    pattern = r'^@[A-Za-z0-9_]{5,32}$'
    return bool(re.match(pattern, username)) and username.lower().endswith(('bot', 'Bot'))

async def enable_inline(bot: Client, username: str):
    try:
        await bot.send_message("BotFather", "/setinline")
        await asyncio.sleep(1)
        await bot.send_message("BotFather", f"@{username}")
        await asyncio.sleep(1)
        await bot.send_message("BotFather", "Search")
        await asyncio.sleep(2)
        logger.info(f"✅ Enabled inline mode for @{username}")
    except Exception as e:
        logger.error(f"Failed to enable inline mode for @{username}: {e}")

async def set_bot_description(bot: Client, username: str):
    try:
        await bot.send_message("BotFather", f"/setabouttext")
        await asyncio.sleep(1)
        await bot.send_message("BotFather", f"@{username}")
        await asyncio.sleep(1)
        await bot.send_message("BotFather", "I am a powerful Pyrogram-based userbot.")
        await asyncio.sleep(1)

        await bot.send_message("BotFather", f"/setdescription")
        await asyncio.sleep(1)
        await bot.send_message("BotFather", f"@{username}")
        await asyncio.sleep(1)
        await bot.send_message("BotFather", "Click /start to explore my commands.")
        await asyncio.sleep(1)

        logger.info(f"✅ Description and about text set for @{username}")
    except Exception as e:
        logger.warning(f"Couldn't set bot description for @{username}: {e}")

async def set_bot_picture(bot: Client, username: str, photo_path: str = "assets/bot.jpg"):
    if not os.path.exists(photo_path):
        logger.warning(f"Bot photo not found: {photo_path}")
        return
    try:
        await bot.send_message("BotFather", "/setuserpic")
        await asyncio.sleep(1)
        await bot.send_message("BotFather", f"@{username}")
        await asyncio.sleep(1)
        await bot.send_photo("BotFather", photo=photo_path)
        await asyncio.sleep(2)
        logger.info(f"✅ Bot profile picture set for @{username}")
    except Exception as e:
        logger.warning(f"Couldn't set bot photo for @{username}: {e}")

async def add_bot_to_log_group(bot: Client, username: str, owner_id: int):
    
    if Seprate_ == True:
        log_chat_id = lixdb.get(f"LOG_CHAT_ID:{owner_id}")
    else:
        log_chat_id = lixdb.get(f"LOG_CHAT_ID")
    
    if not log_chat_id:
        logger.warning("⚠️ No log group found in DB to add the bot to.")
        return

    try:
        bot_user = await bot.get_users(username)
        bot_id = bot_user.id
    except Exception as e:
        logger.error(f"Unable to resolve bot username @{username}: {e}")
        return

    try:
        invite_link = await bot.export_chat_invite_link(int(log_chat_id))
        await asyncio.sleep(1)

        await bot.send_message("BotFather", "/setjoingroups")
        await asyncio.sleep(1)
        await bot.send_message("BotFather", f"@{username}")
        await asyncio.sleep(1)
        await bot.send_message("BotFather", "Enable")
        await asyncio.sleep(1)

        await bot.send_message(log_chat_id, f"🔗 Adding @{username} to this group...")
        await asyncio.sleep(1)

        already_member = False
        try:
            member = await bot.get_chat_member(int(log_chat_id), bot_id)
            if member.status not in ("left", "kicked"):
                already_member = True
        except Exception:
            already_member = False

        if not already_member:
            try:
                await bot.join_chat(invite_link)
                logger.info(f"Bot joined log group {log_chat_id}")
            except UserAlreadyParticipant:
                logger.info(f"Bot is already a participant in log group {log_chat_id}")
            except RPCError as e:
                if "USER_ALREADY_PARTICIPANT" in str(e):
                    logger.info(f"Bot is already a participant in log group {log_chat_id}")
                else:
                    raise
            try:
                await bot.promote_chat_member(
                    chat_id=log_chat_id,
                    user_id=bot_id,
                    privileges=privileges
                )
                print("✅ User promoted!")
        
            except Exception as e:
                await print(f"ERROR:- {e}")


        logger.info(f"✅ Bot added and promoted in log group {log_chat_id}")
    except Exception as e:
        logger.warning(f"Couldn't add/promote bot to log group {log_chat_id}: {e}")

async def setup_bot_token(client: Client):
    owner_id = await get_owner_id(client)
    BOTFATHER = "BotFather"
    
    if Seprate_ == True:
        key = f"BOT_TOKEN:{owner_id}"
    else:
        key = "BOT_TOKEN"

    if lixdb.exists(key):
        logger.info(f"[LOG] Bot token already exists: {lixdb.get(key)}")
        return True

    me = await client.get_me()
    name = f"{me.first_name}'s Bot"
    username = f"@{me.username}_bot" if me.username else f"@cylix_{str(me.id)[-5:]}_bot"

    if not await validate_username(username):
        username = f"@cylix_{str(me.id)[-6:]}{randint(100, 999)}_bot"

    logger.info(f"Creating new bot via @BotFather with username {username}...")

    try:
        try:
            await client.invoke(Unblock(id=await client.resolve_peer(BOTFATHER)))
        except FloodWait as e:
            logger.info(f"[INFO] Unblock wait: {e.value}s")
            await asyncio.sleep(e.value)
            await client.invoke(Unblock(id=await client.resolve_peer(BOTFATHER)))

        await client.send_message(BOTFATHER, "/cancel")
        await asyncio.sleep(1)
        await client.send_message(BOTFATHER, "/newbot")
        await asyncio.sleep(2)
        await client.send_message(BOTFATHER, name)
        await asyncio.sleep(2)
        await client.send_message(BOTFATHER, username)
        await asyncio.sleep(3)

        messages = [m async for m in client.get_chat_history(BOTFATHER, limit=5)]
        final = "".join(m.text for m in messages if m.text)

        if "too many attempts" in final:
            retry = re.search(r'try again in (\d+)', final)
            wait = int(retry.group(1)) if retry else 3600
            logger.critical(f"Too many attempts. Retry in {wait}s.")
            return False
        if "can't add more than" in final:
            logger.critical("Bot creation limit reached.")
            return False
        if "That I cannot do" in final or "username is already taken" in final:
            username = f"@cylix_{str(me.id)[-6:]}{randint(100, 999)}_bot"
            if not await validate_username(username):
                return False
            await client.send_message(BOTFATHER, username)
            await asyncio.sleep(3)
            messages = [m async for m in client.get_chat_history(BOTFATHER, limit=5)]
            final = "".join(m.text for m in messages if m.text)

        if "Done!" in final:
            token = re.search(r'\d+:[A-Za-z0-9_-]+', final)
            if token:
                lixdb.set(key, token.group())
                logger.info(f"✅ Bot token saved: {token.group()}")
                await enable_inline(client, username.lstrip('@'))
                await set_bot_description(client, username.lstrip('@'))
                await set_bot_picture(client, username.lstrip('@'))
                await add_bot_to_log_group(client, username.lstrip('@'), owner_id)
                logger.info(f"✅ Successfully created bot: {username}")
                return True
            else:
                logger.error("Couldn't extract token. Add manually.")
                return False

        logger.critical(f"Bot creation failed for {username}.")
        return False

    except FloodWait as e:
        logger.info(f"Flood wait: {e.value} seconds.")
    except Exception as e:
        logger.error(f"Unhandled error: {e}")
        return False
