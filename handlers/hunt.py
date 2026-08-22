from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database.users import UsersDAO
from services.pokeapi import PokeAPIService
from services.spawn import SpawnService
from utils.logger import logger

def hunt_keyboard(spawn_id: str, mode: str = "hunt") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🔴 Catch", callback_data=f"catch_{spawn_id}"),
            InlineKeyboardButton("💡 Hint", callback_data=f"hint_{spawn_id}")
        ],
        [
            InlineKeyboardButton("❌ Cancel Hunt", callback_data=f"cancel_hunt_{spawn_id}")
        ]
    ])

def register_hunt_handlers(app: Client):

    async def start_hunting_session(client: Client, message: Message, safari_mode: bool = False):
        user_id = message.from_user.id
        users_dao = UsersDAO(client.db)
        user = await users_dao.get_user(user_id)
        if not user:
            user = await users_dao.create_user(user_id, message.from_user.username or "", message.from_user.first_name or "Trainer")

        selected_region = user.get("selected_region", "Kanto")

        pokeapi_service = PokeAPIService(client.db)
        spawn_service = SpawnService(client.db, pokeapi_service)

        spawn_doc = await spawn_service.spawn_in_chat(
            chat_id=message.chat.id,
            region=selected_region,
            safari_mode=safari_mode
        )

        if not spawn_doc:
            await message.reply_text("❌ Failed to spawn a wild Pokémon.")
            return

        mode_name = "🌴 SAFARI HUNT" if safari_mode else "🌲 HUNT"
        shiny_str = "✨ SHINY " if spawn_doc.get("is_shiny") else ""

        caption = (
            f"**{mode_name} (Region: {selected_region})**\n\n"
            f"🌲 **A wild {shiny_str}{spawn_doc['name']} appeared!**\n"
            f"⭐ Rarity: **{spawn_doc['rarity']}**\n\n"
            f"❓ Can you catch it?"
        )

        kb = hunt_keyboard(spawn_doc["spawn_id"], mode="safari" if safari_mode else "hunt")

        try:
            if spawn_doc.get("artwork"):
                await message.reply_photo(photo=spawn_doc["artwork"], caption=caption, reply_markup=kb)
            else:
                await message.reply_text(caption, reply_markup=kb)
        except Exception as e:
            logger.error(f"Error sending hunt message: {e}")
            await message.reply_text(caption, reply_markup=kb)

    @app.on_message(filters.command("hunt"))
    async def hunt_command(client: Client, message: Message):
        await start_hunting_session(client, message, safari_mode=False)

    @app.on_message(filters.command("safari"))
    async def safari_command(client: Client, message: Message):
        await start_hunting_session(client, message, safari_mode=True)

    @app.on_callback_query(filters.regex("^cancel_hunt_(.+)$"))
    async def cancel_hunt_cb(client: Client, callback_query: CallbackQuery):
        spawn_id = callback_query.matches[0].group(1)
        await client.db.spawns.update_one({"spawn_id": spawn_id}, {"$set": {"active": False}})
        try:
            await callback_query.message.edit_reply_markup(reply_markup=None)
            await callback_query.message.reply_text("❌ Hunt cancelled.")
        except Exception:
            pass
        await callback_query.answer("Hunt cancelled.")
