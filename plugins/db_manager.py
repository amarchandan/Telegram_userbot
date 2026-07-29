from pyrogram import Client, filters
from pyrogram.types import Message
from pybot import lixdb
from pybot.core.command_handler import command
from pybot.core.logger import logger

DEFAULT_COLLECTION = "key_value"

def get_coll(name: str = None):
    return lixdb.get_collection(name or DEFAULT_COLLECTION)

@command("dbset")
async def db_set(client: Client, message: Message):
    # Usage: /dbset key value [collection]
    args = message.text.split(maxsplit=3)
    if len(args) < 3:
        return await message.reply("Usage: /dbset <key> <value> [collection]")

    key = args[1]
    value = args[2]
    collection = args[3] if len(args) > 3 else DEFAULT_COLLECTION

    coll = get_coll(collection)
    ok = coll.set(key, value)

    if ok:
        logger.info(f"[DB] SET {collection}:{key} = {value}")
        await message.reply(f"✅ Set `{key}` = `{value}` in `{collection}`")
    else:
        await message.reply("❌ Failed to set key")


@command("dbget")
async def db_get(client: Client, message: Message):
    """
    Usage: .dbget <key>
    Get a value from the database.
    """
    if len(message.command) < 2:
        return await message.reply("⚠️ Usage: `.dbget <key>`")

    key = message.command[1]
    value = lixdb.get(key)
    if value is None:
        await message.reply(f"❌ Key `{key}` not found.")
    else:
        await message.reply(f"📦 `{key}` = `{value}`")


@command("dbdel")
async def db_del(client: Client, message: Message):
    """
    Usage: .dbdel <key>
    Delete a key from the database.
    """
    if len(message.command) < 2:
        return await message.reply("⚠️ Usage: `.dbdel <key>`")

    key = message.command[1]
    if lixdb.exists(key):
        lixdb.delete(key)
        await message.reply(f"🗑️ Key `{key}` deleted.")
    else:
        await message.reply(f"❌ Key `{key}` does not exist.")


@command("dbexists")
async def db_exists(client: Client, message: Message):
    """
    Usage: .dbexists <key>
    Check if a key exists in the database.
    """
    if len(message.command) < 2:
        return await message.reply("⚠️ Usage: `.dbexists <key>`")

    key = message.command[1]
    if lixdb.exists(key):
        await message.reply(f"✅ Key `{key}` exists.")
    else:
        await message.reply(f"❌ Key `{key}` not found.")


@command("dblist")
async def db_list(client: Client, message: Message):
    """
    Usage: .dblist
    List all keys in the database.
    """
    try:
        keys = lixdb.keys("*")  # Assuming your ixdb supports .keys()
        if not keys:
            return await message.reply("📭 No keys found in the database.")

        text = "**📂 Database Keys:**\n"
        for k in keys:
            text += f"• `{k}`\n"
        await message.reply(text)
    except Exception as e:
        await message.reply(f"⚠️ Error listing keys:\n`{e}`")

