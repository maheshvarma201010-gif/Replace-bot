from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery
from database.users import UsersDAO
from database.pokemon import PokemonDAO
from services.pokeapi import PokeAPIService
from utils.keyboards import main_menu_keyboard, starter_keyboard
from utils.logger import logger

STARTER_MAP = {
    "starter_bulbasaur": 1,
    "starter_charmander": 4,
    "starter_squirtle": 7
}

def register_start_handlers(app: Client):

    @app.on_message(filters.command("start"))
    async def start_command(client: Client, message: Message):
        user_id = message.from_user.id
        username = message.from_user.username or ""
        name = message.from_user.first_name or "Trainer"

        users_dao = UsersDAO(client.db)
        user = await users_dao.get_user(user_id)

        if not user:
            await users_dao.create_user(user_id, username, name)
            user = await users_dao.get_user(user_id)

        if not user.get("has_starter", False):
            text = (
                f"👋 Welcome to Pokémon World, {name}!\n\n"
                "🌟 **Choose your starter Pokémon!**\n\n"
                "🌿 Bulbasaur\n"
                "🔥 Charmander\n"
                "💧 Squirtle\n\n"
                "Choose wisely! You can select only once."
            )
            await message.reply_text(text, reply_markup=starter_keyboard())
        else:
            text = (
                f"🎮 **Pokémon World**\n\n"
                f"Welcome back, **{name}**!\n"
                "Explore the Pokémon world, catch wild Pokémon, battle trainers, trade, and become the champion!"
            )
            await message.reply_text(text, reply_markup=main_menu_keyboard())

    @app.on_callback_query(filters.regex("^starter_"))
    async def choose_starter_cb(client: Client, callback_query: CallbackQuery):
        user_id = callback_query.from_user.id
        users_dao = UsersDAO(client.db)
        user = await users_dao.get_user(user_id)

        if not user:
            await callback_query.answer("User profile not found. Please type /start.", show_alert=True)
            return

        if user.get("has_starter", False):
            await callback_query.answer("You have already chosen your starter Pokémon!", show_alert=True)
            return

        starter_key = callback_query.data
        if starter_key not in STARTER_MAP:
            await callback_query.answer("Invalid starter choice.", show_alert=True)
            return

        pokemon_id = STARTER_MAP[starter_key]
        pokeapi_service = PokeAPIService(client.db)
        poke_data = await pokeapi_service.get_pokemon_data(str(pokemon_id))

        if not poke_data:
            await callback_query.answer("Failed to load starter data. Try again.", show_alert=True)
            return

        pokemon_dao = PokemonDAO(client.db)
        instance = await pokemon_dao.create_pokemon_instance(
            owner_id=user_id,
            pokemon_id=poke_data["pokemon_id"],
            name=poke_data["display_name"],
            base_stats=poke_data["base_stats"],
            types=poke_data["types"],
            moves=poke_data["moves"],
            is_shiny=False,
            level=5
        )

        await users_dao.set_starter_chosen(user_id)

        caption = (
            f"🎉 **Congratulations!**\n\n"
            f"You received **{poke_data['display_name']}** as your starter Pokémon!\n\n"
            f"⭐ **Level**: 5\n"
            f"❤️ **HP**: {instance['stats']['hp']}\n"
            f"⚔️ **Attack**: {instance['stats']['attack']}\n"
            f"🛡 **Defense**: {instance['stats']['defense']}\n\n"
            f"Your journey begins now! Use the menu below to explore."
        )

        if poke_data.get("artwork"):
            try:
                await callback_query.message.reply_photo(
                    photo=poke_data["artwork"],
                    caption=caption,
                    reply_markup=main_menu_keyboard()
                )
                await callback_query.message.delete()
            except Exception:
                await callback_query.message.edit_text(caption, reply_markup=main_menu_keyboard())
        else:
            await callback_query.message.edit_text(caption, reply_markup=main_menu_keyboard())

        await callback_query.answer("Starter chosen successfully!")

    @app.on_callback_query(filters.regex("^menu_main$"))
    async def main_menu_cb(client: Client, callback_query: CallbackQuery):
        name = callback_query.from_user.first_name or "Trainer"
        text = (
            f"🎮 **Pokémon World**\n\n"
            f"Welcome back, **{name}**!\n"
            "Explore the Pokémon world, catch wild Pokémon, battle trainers, trade, and become the champion!"
        )
        try:
            await callback_query.message.edit_text(text, reply_markup=main_menu_keyboard())
        except Exception:
            await callback_query.message.reply_text(text, reply_markup=main_menu_keyboard())
        await callback_query.answer()
