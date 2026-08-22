from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery
from database.users import UsersDAO
from database.pokemon import PokemonDAO
from utils.keyboards import main_menu_keyboard

def register_profile_handlers(app: Client):

    async def send_profile(client: Client, target_message_or_cb, user_id: int):
        users_dao = UsersDAO(client.db)
        pokemon_dao = PokemonDAO(client.db)

        user = await users_dao.get_user(user_id)
        if not user:
            user = await users_dao.create_user(
                user_id,
                getattr(target_message_or_cb.from_user, "username", "") or "",
                getattr(target_message_or_cb.from_user, "first_name", "Trainer")
            )

        count = await pokemon_dao.count_user_pokemon(user_id)

        name = user.get("name", "Trainer")
        level = user.get("level", 1)
        xp = user.get("xp", 0)
        coins = user.get("coins", 0)
        wins = user.get("wins", 0)
        losses = user.get("losses", 0)

        profile_text = (
            f"👤 **Trainer Profile**\n\n"
            f"👨 **Name**: {name}\n"
            f"⭐ **Level**: {level}\n"
            f"✨ **XP**: {xp:,}\n"
            f"💰 **Coins**: {coins:,}\n"
            f"🐾 **Pokémon**: {count}\n"
            f"⚔️ **Wins**: {wins}\n"
            f"💀 **Losses**: {losses}"
        )

        if isinstance(target_message_or_cb, CallbackQuery):
            try:
                await target_message_or_cb.message.edit_text(profile_text, reply_markup=main_menu_keyboard())
            except Exception:
                await target_message_or_cb.message.reply_text(profile_text, reply_markup=main_menu_keyboard())
            await target_message_or_cb.answer()
        else:
            await target_message_or_cb.reply_text(profile_text, reply_markup=main_menu_keyboard())

    @app.on_message(filters.command("profile"))
    async def profile_command(client: Client, message: Message):
        await send_profile(client, message, message.from_user.id)

    @app.on_callback_query(filters.regex("^menu_profile$"))
    async def profile_cb(client: Client, callback_query: CallbackQuery):
        await send_profile(client, callback_query, callback_query.from_user.id)
