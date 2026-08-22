from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery
from database.pokemon import PokemonDAO
from services.evolution import EvolutionService
from services.pokeapi import PokeAPIService
from utils.keyboards import inventory_keyboard, main_menu_keyboard
from utils.helpers import ITEM_NAME_MAP

def register_inventory_handlers(app: Client):

    async def send_inventory(client: Client, target_msg_or_cb, user_id: int):
        inv_doc = await client.db.inventory.find_one({"user_id": user_id})
        items = inv_doc.get("items", {}) if inv_doc else {}

        item_lines = []
        for key, name in ITEM_NAME_MAP.items():
            count = items.get(key, 0)
            item_lines.append(f"{name}: **{count}**")

        inv_text = "🎒 **Your Inventory**\n\n" + "\n".join(item_lines)

        if isinstance(target_msg_or_cb, CallbackQuery):
            try:
                await target_msg_or_cb.message.edit_text(inv_text, reply_markup=inventory_keyboard(items))
            except Exception:
                await target_msg_or_cb.message.reply_text(inv_text, reply_markup=inventory_keyboard(items))
            await target_msg_or_cb.answer()
        else:
            await target_msg_or_cb.reply_text(inv_text, reply_markup=inventory_keyboard(items))

    @app.on_message(filters.command("inventory"))
    async def inventory_command(client: Client, message: Message):
        await send_inventory(client, message, message.from_user.id)

    @app.on_callback_query(filters.regex("^menu_inventory$"))
    async def inventory_cb(client: Client, callback_query: CallbackQuery):
        await send_inventory(client, callback_query, callback_query.from_user.id)

    @app.on_callback_query(filters.regex("^useitem_(.+)$"))
    async def use_item_cb(client: Client, callback_query: CallbackQuery):
        item_key = callback_query.matches[0].group(1)
        user_id = callback_query.from_user.id

        inv_doc = await client.db.inventory.find_one({"user_id": user_id})
        items = inv_doc.get("items", {}) if inv_doc else {}

        if items.get(item_key, 0) <= 0:
            await callback_query.answer("❌ You don't have this item!", show_alert=True)
            return

        pokemon_dao = PokemonDAO(client.db)
        user_pokemon = await pokemon_dao.get_user_pokemon(user_id, limit=1)

        if not user_pokemon:
            await callback_query.answer("You don't have any Pokémon to use this item on!", show_alert=True)
            return

        active_pokemon = user_pokemon[0]

        if item_key == "rare_candy":
            # Deduct item
            await client.db.inventory.update_one({"user_id": user_id}, {"$inc": {"items.rare_candy": -1}})
            # Level up
            res = await pokemon_dao.add_xp(active_pokemon["instance_id"], 50)
            text = f"🍬 Used 1x Rare Candy on {active_pokemon['name']}!\n\n🎉 LEVEL UP!\n{active_pokemon['name']} reached Level {res['new_level']}!"
            await callback_query.message.edit_text(text, reply_markup=main_menu_keyboard())
            await callback_query.answer("Used Rare Candy!")
            return

        if "stone" in item_key:
            pokeapi_service = PokeAPIService(client.db)
            evolution_service = EvolutionService(pokeapi_service)
            evo_target = await evolution_service.check_evolution(
                pokemon_id=active_pokemon["pokemon_id"],
                level=active_pokemon["level"],
                item_used=item_key
            )

            if not evo_target:
                await callback_query.answer(f"{active_pokemon['name']} cannot evolve with this stone!", show_alert=True)
                return

            # Evolve
            await client.db.inventory.update_one({"user_id": user_id}, {"$inc": {f"items.{item_key}": -1}})
            await pokemon_dao.evolve_pokemon(
                instance_id=active_pokemon["instance_id"],
                new_pokemon_id=evo_target["pokemon_id"],
                new_name=evo_target["display_name"],
                new_base_stats=evo_target["base_stats"],
                new_types=evo_target["types"],
                new_moves=evo_target["moves"]
            )

            text = (
                f"✨ **EVOLUTION!** ✨\n\n"
                f"{active_pokemon['name']} evolved into **{evo_target['display_name']}** using {ITEM_NAME_MAP.get(item_key, item_key)}!"
            )
            await callback_query.message.edit_text(text, reply_markup=main_menu_keyboard())
            await callback_query.answer("Pokémon Evolved!")
            return

        await callback_query.answer("Item cannot be used right now.", show_alert=True)

    @app.on_message(filters.command("top"))
    @app.on_callback_query(filters.regex("^menu_top$"))
    async def leaderboard_handler(client: Client, target_msg_or_cb):
        from database.users import UsersDAO
        users_dao = UsersDAO(client.db)
        top_users = await users_dao.get_top_users(sort_by="level", limit=10)

        lines = ["🏆 **Top Trainers Leaderboard**\n"]
        for idx, u in enumerate(top_users, start=1):
            badge = "🥇" if idx == 1 else "🥈" if idx == 2 else "🥉" if idx == 3 else f"{idx}."
            lines.append(f"{badge} **{u.get('name', 'Trainer')}** — Lv. {u.get('level', 1)} | {u.get('coins', 0):,} 💰 | {u.get('wins', 0)} Wins")

        text = "\n".join(lines)

        if isinstance(target_msg_or_cb, CallbackQuery):
            try:
                await target_msg_or_cb.message.edit_text(text, reply_markup=main_menu_keyboard())
            except Exception:
                await target_msg_or_cb.message.reply_text(text, reply_markup=main_menu_keyboard())
            await target_msg_or_cb.answer()
        else:
            await target_msg_or_cb.reply_text(text, reply_markup=main_menu_keyboard())
