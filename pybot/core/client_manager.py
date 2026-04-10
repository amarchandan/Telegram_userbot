from pybot.core.logger import logger
from pyrogram import Client
from pyrogram.enums import ParseMode
from config import API_ID, API_HASH, SESSION
from pybot.core.state import live_clients, clients

async def create_all_clients():
    for index, session_string in enumerate(SESSION):
        client_name = f"userbot_{index}"
        client = Client(
            name=client_name,
            api_id=API_ID,
            api_hash=API_HASH,
            session_string=session_string,
            parse_mode=ParseMode.HTML
        )

        started = False

        try:
            await client.start()
            started = True
            await client.get_me()
            live_clients.append(client)
            logger.info(f"✅ {client_name}: Session is valid and connected.")
        except Exception as e:
            logger.error(f"❌ {client_name}: Dead Session - {str(e)}")
        finally:
            if started and client not in live_clients:
                await client.stop()

    clients.extend(live_clients)
    return live_clients
