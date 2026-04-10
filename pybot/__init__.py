import time, os
from dotenv import dotenv_values
from config import DATABASE, validate_config
from .database import CylixDB
from .core.logger import logger
__version__ = "0.0.0"

logger.info(" Starting userbot...")
    
start_time = time.time()

logger.info(" Validating configuration...")
validate_config()
logger.info(" Configuration validated successfully.")

logger.info(" Connecting to database...")
if not DATABASE:
    logger.warning(" No database configured, using in-memory database.")
lixdb = CylixDB(DATABASE).connect()
logger.info(" Database connection established.")

async def save_env_to_db():
    env_vars = dotenv_values(".env")
    for key, value in env_vars.items():
        if value:
            lixdb.set(key, value)
            logger.info(f"[ENV->DB] Saved: {key} = {value}")
