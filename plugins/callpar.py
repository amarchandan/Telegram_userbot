from pyrogram import Client
from pyrogram.types import Message
from pyrogram.raw.functions.channels import GetFullChannel
from pyrogram.raw.functions.phone import GetGroupParticipants
from pyrogram.raw.types import InputGroupCall
from pyrogram.enums import parse_mode
from pybot.core.command_handler import command, lang_reply, lang_text
from pybot.core.logger import logger


@command("vcinfo", description="Show active voice chat participants", usage="vcinfo")
async def call_members(client: Client, message: Message):
    chat = message.chat
    if not chat or not str(chat.id).startswith("-100"):
        return await lang_reply(message, "not_in_group")

    try:
        full = await client.invoke(GetFullChannel(channel=await client.resolve_peer(chat.id)))
        call_info = full.full_chat.call
        if not call_info:
            return await lang_reply(message, "no_active_voice_chat")

        input_call = InputGroupCall(
            id=call_info.id,
            access_hash=call_info.access_hash
        )

        result = await client.invoke(GetGroupParticipants(
            call=input_call,
            ids=[],
            sources=[],
            offset="",
            limit=100
        ))

        users = {user.id: user for user in result.users}
        participants = result.participants

        if not participants:
            return await lang_reply(message, "call_no_participants")

        text = ""
        for p in participants:
            user_id = p.peer.user_id
            user = users.get(user_id)
            name = f"<a href=\"tg://user?id={user_id}\">{user.first_name}</a>"
            status = "muted" if p.muted else "speaking"
            text += f"• {name} — <b>{status}</b>\n"

        await message.reply(f"{await lang_text(message, "call_participants")}\n\n{text}")

    except Exception as e:
        error_msg = await lang_text(message, "call_participant_error").format(e=e)
        await message.reply(error_msg)
