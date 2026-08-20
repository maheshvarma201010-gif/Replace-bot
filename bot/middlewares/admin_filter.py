from pyrogram import filters
from pyrogram.types import Message, CallbackQuery
from config import config

def is_admin_filter():
    """Custom Pyrogram filter checking if user is an authorized admin."""
    async def func(flt, client, update):
        user_id = None
        if isinstance(update, Message):
            user_id = update.from_user.id if update.from_user else None
        elif isinstance(update, CallbackQuery):
            user_id = update.from_user.id if update.from_user else None

        if not user_id:
            return False

        # Check config admin list first
        if user_id in config.ADMIN_IDS:
            return True

        # Check database admin list
        if hasattr(client, "db") and client.db:
            db_admins = await client.db.get_admins()
            if user_id in db_admins:
                return True

        return False

    return filters.create(func)

admin_only = is_admin_filter()
