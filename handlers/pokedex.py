import math
from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery
from database.pokemon import PokemonDAO
from services.pokeapi import PokeAPIService
from utils.keyboards import pokedex_list_keyboard
from utils.helpers import format_types, get_stat_summary, get_iv_summary
from utils.logger import logger

PAGE_SIZE = 5

def register_pokedex_handlers(app: Client):

    async def send_pokedex_page(client: Client, target_msg_or_cb, user_id: int, page: int = 1):
        pokemon_dao = PokemonDAO(client.db)
        total_pokemon = await pokemon_dao.count_user_pokemon(user_id)

        if total_pokemon == 0:
            msg = "📖 **Pokédex**\n\nYou haven't caught any Pokémon yet!"
            if isinstance(target_msg_or_cb, CallbackQuery):
                await target_msg_or_cb.message.edit_text(msg)
                await target_msg_or_cb.answer()
            else:
                await target_msg_or_cb.reply_text(msg)
            return

        total_pages = max(1, math.ceil(total_pokemon / PAGE_SIZE))
        page = max(1, min(page, total_pages))

        skip = (page - 1) * PAGE_SIZE
        pokemon_list = await pokemon_dao.get_user_pokemon(user_id, limit=PAGE_SIZE, skip=skip)

        kb = pokedex_list_keyboard(pokemon_list, page, total_pages)
        text = f"📖 **Pokédex** (Total: {total_pokemon})\n\nSelect a Pokémon to view detailed information:"

        if isinstance(target_msg_or_cb, CallbackQuery):
            try:
                await target_msg_or_cb.message.edit_text(text, reply_markup=kb)
            except Exception:
                await target_msg_or_cb.message.reply_text(text, reply_markup=kb)
            await target_msg_or_cb.answer()
        else:
            await target_msg_or_cb.reply_text(text, reply_markup=kb)

    @app.on_message(filters.command("pokedex"))
    async def pokedex_command(client: Client, message: Message):
        await send_pokedex_page(client, message, message.from_user.id, 1)

    @app.on_callback_query(filters.regex("^menu_pokedex$"))
    async def pokedex_cb(client: Client, callback_query: CallbackQuery):
        await send_pokedex_page(client, callback_query, callback_query.from_user.id, 1)

    @app.on_callback_query(filters.regex("^pokedex_page_(\\d+)$"))
    async def pokedex_page_cb(client: Client, callback_query: CallbackQuery):
        page = int(callback_query.matches[0].group(1))
        await send_pokedex_page(client, callback_query, callback_query.from_user.id, page)

    @app.on_callback_query(filters.regex("^pok_details_(.+)$"))
    async def pokedex_details_cb(client: Client, callback_query: CallbackQuery):
        instance_id = callback_query.matches[0].group(1)
        pokemon_dao = PokemonDAO(client.db)
        instance = await pokemon_dao.get_instance(instance_id)

        if not instance:
            await callback_query.answer("Pokémon not found.", show_alert=True)
            return

        pokeapi_service = PokeAPIService(client.db)
        poke_data = await pokeapi_service.get_pokemon_data(str(instance["pokemon_id"]))

        shiny_str = "✨ Yes" if instance.get("is_shiny") else "No"
        types_str = format_types(instance.get("types", []))
        moves_str = ", ".join([m.capitalize() for m in instance.get("moves", [])[:4]]) or "None"
        ability_str = poke_data["abilities"][0].capitalize() if poke_data and poke_data.get("abilities") else "Unknown"

        details_text = (
            f"📖 **Pokédex Details**\n\n"
            f"📌 **Name**: {instance['name']}\n"
            f"🔢 **Pokédex #**: #{instance['pokemon_id']}\n"
            f"🏷️ **Types**: {types_str}\n"
            f"⭐ **Level**: {instance['level']}\n"
            f"✨ **XP**: {instance.get('xp', 0)}\n"
            f"🌟 **Shiny**: {shiny_str}\n"
            f"🧬 **Ability**: {ability_str}\n"
            f"💥 **Moves**: {moves_str}\n\n"
            f"📊 **Stats**:\n{get_stat_summary(instance['stats'])}\n\n"
            f"📈 **IVs**:\n{get_iv_summary(instance['ivs'])}"
        )

        artwork = poke_data["shiny_artwork"] if instance.get("is_shiny") else poke_data.get("artwork")

        if artwork:
            try:
                await callback_query.message.reply_photo(photo=artwork, caption=details_text)
                await callback_query.answer()
            except Exception as e:
                logger.error(f"Failed to send artwork image: {e}")
                await callback_query.message.reply_text(details_text)
                await callback_query.answer()
        else:
            await callback_query.message.reply_text(details_text)
            await callback_query.answer()
