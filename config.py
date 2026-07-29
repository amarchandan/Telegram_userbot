import os
from dotenv import load_dotenv

load_dotenv()

API_ID = int(os.getenv("API_ID", 0))
API_HASH = os.getenv("API_HASH")
SESSION = [s for s in os.getenv("SESSION", "").split() if s]
DATABASE = os.getenv("DATABASE", "").strip()
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
COMMAND_PREFIXES = [p for p in os.getenv("COMMAND_PREFIXES", ".").strip().split() if p] or ["."]
Seprate_ = os.getenv("Seprate_", "").strip()


def parse_bool(value: str) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}

SEPARATE_MODE = parse_bool(Seprate_)

def validate_config():
    """Validate required configuration"""
    if not API_ID or API_ID == 0:
        raise ValueError("API_ID is required")
    if not API_HASH:
        raise ValueError("API_HASH is required")
    if not SESSION:
        raise ValueError("SESSION must be a non-empty list")