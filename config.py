import os
from dotenv import load_dotenv

load_dotenv()

API_ID = int(os.getenv("API_ID", 0))
API_HASH = os.getenv("API_HASH")
SESSION = os.getenv("SESSION", "").strip().split()
DATABASE = os.getenv("DATABASE", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
COMMAND_PREFIXES = os.getenv("COMMAND_PREFIXES", ".").strip().split()
Seprate_ = os.getenv("Seprate_", "")

def validate_config():
    """Validate required configuration"""
    if not API_ID or API_ID == 0:
        raise ValueError("API_ID is required")
    if not API_HASH:
        raise ValueError("API_HASH is required")
    if not SESSION or not isinstance(SESSION, list):
        raise ValueError("SESSION must be a non-empty list")