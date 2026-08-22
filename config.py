import os
from typing import List
from dotenv import load_dotenv

load_dotenv()

def clean_val(val: str) -> str:
    if not val:
        return ""
    return val.strip().strip("'").strip('"')

class Config:
    BOT_TOKEN: str = clean_val(os.getenv("BOT_TOKEN", ""))
    MONGO_URI: str = clean_val(os.getenv("MONGO_URI", "mongodb://localhost:27017"))

    raw_db_name = clean_val(os.getenv("DATABASE_NAME", "pokemon_bot"))
    # Replace spaces or invalid database characters with underscores
    DATABASE_NAME: str = raw_db_name.replace(" ", "_").replace("/", "_").replace("\\", "_").replace(".", "_") or "pokemon_bot"

    API_ID: int = int(clean_val(os.getenv("API_ID", "6")) or "6")
    API_HASH: str = clean_val(os.getenv("API_HASH", "eb06d4abfb49dc3eeb1aeb98ae0f581e")) or "eb06d4abfb49dc3eeb1aeb98ae0f581e"

    OWNER_ID: int = int(clean_val(os.getenv("OWNER_ID", "0")) or "0")

    raw_admin_ids = clean_val(os.getenv("ADMIN_IDS", ""))
    ADMIN_IDS: List[int] = []
    if raw_admin_ids:
        try:
            ADMIN_IDS = [int(x.strip()) for x in raw_admin_ids.split(",") if x.strip()]
        except ValueError:
            ADMIN_IDS = []

    if OWNER_ID and OWNER_ID not in ADMIN_IDS:
        ADMIN_IDS.append(OWNER_ID)

    def validate(self):
        if not self.BOT_TOKEN:
            raise ValueError("BOT_TOKEN is required in .env or environment variables.")
        if not self.MONGO_URI:
            raise ValueError("MONGO_URI is required in .env or environment variables.")

config = Config()
