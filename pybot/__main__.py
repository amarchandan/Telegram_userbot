import asyncio
from pyrogram import idle
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from pybot import lixdb, save_env_to_db
from .core.client_manager import create_all_clients
from .core.plugin_loader import load_plugins
from .core.logger import logger
from .core.auto_setup import setup_logs_group, setup_bot_token
from .core.command_handler import bind_handlers

from pyrogram.raw import functions


async def scheduled_task():
    """Run periodic task, e.g., cleanup, reporting, etc."""
    logger.info("Scheduled task executed!")

Seprate_ = lixdb.get("Seprate_")

async def start_all():
    logger.info("Load configuration...")
    await save_env_to_db()
    logger.info(" Creating clients...")
    all_clients = await create_all_clients()
    logger.info(f"Starting clients...")
    if Seprate_ == True:
        for client in all_clients:
            me = await client.get_me()
            logger.info(f"Started: {me.first_name} [@{me.username}] ({me.id})")
            await setup_logs_group(client)
            await setup_bot_token(client)
    else:
        main_client = all_clients[0]
        me = await main_client.get_me()
        logger.info(f"Main Client: {me.first_name} [@{me.username}] ({me.id})")

        await setup_logs_group(main_client)
        await setup_bot_token(main_client)

        chat_id = lixdb.get("LOG_CHAT_ID")
        invite_link = lixdb.get("LOG_INVITE_LINK")

        logger.info(f"LOG_CHAT_ID: {chat_id}")
        logger.info(f"LOG_INVITE_LINK: {invite_link}")

        for client in all_clients[1:]:
            try:
                await client.join_chat(invite_link)
                user = await client.get_me()
                logger.info(f"{user.first_name} joined log group via invite link.")
            except Exception as e:
                logger.error(f"Join failed for client: {e}")

    load_plugins()
    bind_handlers(all_clients)

    logger.info(f"🤖 {len(all_clients)} clients running.")
    
    # Schedule tasks
    # scheduler = AsyncIOScheduler()
    # scheduler.add_job(scheduled_task, "interval", minutes=1)
    # scheduler.start()
    # logger.info("Scheduler started.")

    await idle()

    logger.info("Shutting down...")
    for client in all_clients:
        await client.stop()

    logger.info("All clients stopped.")

if __name__ == "__main__":
    asyncio.run(start_all())