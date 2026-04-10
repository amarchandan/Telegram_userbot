from pybot.core.command_handler import command, lang_reply
from pybot.core.lang_manager import get_string, get_available_languages
from pybot import lixdb

@command("lang", description="set your language", usage=".lang <language_code>", allow_sudo=True)
async def lang_cmd(client, message):
    user_id = message.from_user.id
    args = message.text.split()

    if len(args) < 2:
        return await lang_reply(message, get_string("en", "lang_usage"))

    lang = args[1].lower()
    if lang not in get_available_languages():
        return await lang_reply(message, f"Invalid language. Supported languages are: {', '.join(get_available_languages())}")

    lixdb.set(f"user_lang:{user_id}", lang)
    await lang_reply(message, get_string(lang, "set_lang"))
