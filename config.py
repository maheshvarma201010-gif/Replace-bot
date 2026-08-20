import os
import logging
from typing import List
from dotenv import load_dotenv

load_dotenv()

class Config:
    API_ID: int = int(os.getenv("API_ID", "0"))
    API_HASH: str = os.getenv("API_HASH", "")
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    DATABASE_NAME: str = os.getenv("DATABASE_NAME", "telegram_replace_bot")

    # Parse comma-separated ADMIN_IDS
    _admin_ids_raw = os.getenv("ADMIN_IDS", "")
    ADMIN_IDS: List[int] = [
        int(x.strip()) for x in _admin_ids_raw.split(",") if x.strip().isdigit() or (x.strip().startswith("-") and x.strip()[1:].isdigit())
    ]

    PORT: int = int(os.getenv("PORT", "10000"))
    HOST: str = os.getenv("HOST", "0.0.0.0")

    # Engine Settings
    CONCURRENCY: int = int(os.getenv("CONCURRENCY", "5"))
    EDIT_SLEEP: float = float(os.getenv("EDIT_SLEEP", "0.1"))
    PROGRESS_UPDATE_INTERVAL: float = float(os.getenv("PROGRESS_UPDATE_INTERVAL", "3.0"))

    @classmethod
    def validate(cls):
        missing = []
        if not cls.API_ID:
            missing.append("API_ID")
        if not cls.API_HASH:
            missing.append("API_HASH")
        if not cls.BOT_TOKEN:
            missing.append("BOT_TOKEN")
        if not cls.MONGO_URI:
            missing.append("MONGO_URI")

        if missing:
            logging.warning(f"Missing essential configuration environment variables: {', '.join(missing)}")

config = Config()
