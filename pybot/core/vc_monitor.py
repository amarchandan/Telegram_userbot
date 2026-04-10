import asyncio
from datetime import datetime
from pyrogram import Client, filters
from pyrogram.raw import functions
from pyrogram.raw.types import InputGroupCall
from pybot.core.command_handler import command
from pybot.core.logger import logger
from pybot import lixdb

VC_STATE = {}  # {chat_id: {user_id: last_seen_state}}

POLL_INTERVAL = 10 # seconds


async def poll_voice_chat(client: Client, chat_id: int):
    while True:
        try:
            full = await client.invoke(functions.channels.GetFullChannel(channel=await client.resolve_peer(chat_id)))
            call_info = full.full_chat.call
            if not call_info:
                lixdb.set(f"vc_monitoring_chats:{chat_id}", {})
            else:
                inp = InputGroupCall(id=call_info.id, access_hash=call_info.access_hash)
                res = await client.invoke(functions.phone.GetGroupParticipants(call=inp, ids=[], sources=[], offset="", limit=100))
                users = {u.id: u for u in res.users}
                curr = {}
                for p in res.participants:
                    curr[p.peer.user_id] = {
                        "muted": p.muted,
                        "can_unmute": p.can_self_unmute,
                        "speaking": getattr(p, "speaking", False),
                        "volume": p.volume
                    }

                prev = lixdb.get(f"vc_monitoring_chats:{chat_id}", default={})
                joined = set(curr) - set(prev)
                left = set(prev) - set(curr)

                for uid in joined:
                    logger.info(f"[VC] +{uid} joined chat {chat_id}")
                for uid in left:
                    logger.info(f"[VC] -{uid} left chat {chat_id}")
                for uid, state in curr.items():
                    if uid in prev:
                        old = prev[uid]
                        if old["muted"] != state["muted"]:
                            logger.info(f"[VC] {uid} mute={state['muted']}")
                        if old["speaking"] != state["speaking"]:
                            logger.info(f"[VC] {uid} speaking={state['speaking']}")

                VC_STATE[chat_id] = curr
        except Exception as e:
            logger.error(f"VC polling error in {chat_id}: {e}")
        await asyncio.sleep(POLL_INTERVAL)
