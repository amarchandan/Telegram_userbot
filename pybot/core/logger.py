import logging
from logging.handlers import RotatingFileHandler
import os
import sys

def setup_logging():
    if not os.path.exists("logs"):
        os.mkdir("logs")

    LOG_FILE = "logs/userbot.log"
    open(LOG_FILE, 'w').close()

    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        "%Y-%m-%d %H:%M:%S"
    )

    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5_000_000,
        backupCount=3,
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logging.getLogger("PyroUltiBot")
logger = setup_logging()