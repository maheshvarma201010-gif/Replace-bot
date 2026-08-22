from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery
from services.spawn import SpawnService
from services.pokeapi import PokeAPIService
from database.pokemon import PokemonDAO
from database.users import UsersDAO
from utils.keyboards import catch_keyboard
from utils.logger import logger

def register_catch_handlers(app: Client):

    @app.on_message(filters.group & ~filters.service)
    async def group_message_spawner(client: Client, message: Message):
        chat_id = message.chat.id
        pokeapi_service = PokeAPIService(client.db)
        spawn_service = SpawnService(client.db, pokeapi_service)

        group = await spawn_service.get_group_settings(chat_id)
        if not group.get("spawn_status", True):
            return

        msg_count = group.get("message_count", 0) + 1
        spawn_interval = group.get("spawn_interval", 10)

        if msg_count >= spawn_interval:
            # Trigger spawn
            await spawn_service.update_group_settings(chat_id, {"message_count": 0})
            spawn_doc = await spawn_service.spawn_in_chat(
                chat_id=chat_id,
                rare_prob=group.get("rare_prob", 0.10),
                leg_prob=group.get("legendary_probability", 0.02),
                shiny_prob=group.get("shiny_probability", 0.05)
            )

            if spawn_doc:
                shiny_text = "✨ SHINY " if spawn_doc.get("is_shiny") else ""
                caption = (
                    f"🌲 **A wild {shiny_text}{spawn_doc['name']} appeared!**\n\n"
                    f"❓ Can you catch it?\n"
                    f"⭐ Rarity: {spawn_doc['rarity']}"
                )

                kb = catch_keyboard(spawn_doc["spawn_id"])
                try:
                    if spawn_doc.get("artwork"):
                        await message.reply_photo(photo=spawn_doc["artwork"], caption=caption, reply_markup=kb)
                    else:
                        await message.reply_text(caption, reply_markup=kb)
                except Exception as e:
                    logger.error(f"Failed to send spawn message: {e}")
                    await message.reply_text(caption, reply_markup=kb)
        else:
            await spawn_service.update_group_settings(chat_id, {"message_count": msg_count})

    @app.on_callback_query(filters.regex("^catch_(.+)$"))
    async def catch_pokemon_cb(client: Client, callback_query: CallbackQuery):
        spawn_id = callback_query.matches[0].group(1)
        user_id = callback_query.from_user.id
        user_name = callback_query.from_user.first_name or "Trainer"

        pokeapi_service = PokeAPIService(client.db)
        spawn_service = SpawnService(client.db, pokeapi_service)

        # Atomic claim check
        claim_res = await spawn_service.claim_spawn(spawn_id, user_id)
        if not claim_res["success"]:
            await callback_query.answer("❌ This Pokémon has already been caught or fled!", show_alert=True)
            return

        spawn_doc = claim_res["spawn"]

        # Ensure user exists in DB
        users_dao = UsersDAO(client.db)
        user = await users_dao.get_user(user_id)
        if not user:
            await users_dao.create_user(
                user_id,
                callback_query.from_user.username or "",
                user_name
            )

        # Create unique instance
        pokemon_dao = PokemonDAO(client.db)
        instance = await pokemon_dao.create_pokemon_instance(
            owner_id=user_id,
            pokemon_id=spawn_doc["pokemon_id"],
            name=spawn_doc["name"],
            base_stats=spawn_doc["base_stats"],
            types=spawn_doc["types"],
            moves=spawn_doc["moves"],
            is_shiny=spawn_doc["is_shiny"],
            level=5
        )

        # Award rewards
        xp_gain = 50 if not spawn_doc["is_shiny"] else 150
        coin_gain = 100 if not spawn_doc["is_shiny"] else 300
        await users_dao.update_coins(user_id, coin_gain)
        await users_dao.add_xp(user_id, xp_gain)

        shiny_str = "✨ SHINY " if spawn_doc["is_shiny"] else ""
        result_text = (
            f"🎉 **Pokémon Caught!**\n\n"
            f"⚡ **{shiny_str}{spawn_doc['name']}**\n\n"
            f"⭐ **Level**: {instance['level']}\n"
            f"❤️ **HP**: {instance['stats']['hp']}\n"
            f"⚔️ **Attack**: {instance['stats']['attack']}\n"
            f"🛡 **Defense**: {instance['stats']['defense']}\n\n"
            f"👤 **Trainer**: {user_name}\n"
            f"💰 **+ {coin_gain} Coins** | ✨ **+ {xp_gain} XP**"
        )

        try:
            await callback_query.message.edit_caption(caption=result_text, reply_markup=None)
        except Exception:
            await callback_query.message.reply_text(result_text)

        await callback_query.answer("🎉 You caught the Pokémon!")

    @app.on_callback_query(filters.regex("^hint_(.+)$"))
    async def hint_cb(client: Client, callback_query: CallbackQuery):
        spawn_id = callback_query.matches[0].group(1)
        spawn_doc = await client.db.spawns.find_one({"spawn_id": spawn_id})

        if not spawn_doc or not spawn_doc.get("active"):
            await callback_query.answer("This spawn is no longer active.", show_alert=True)
            return

        name = spawn_doc["name"]
        hint_name = name[0] + " _ " * (len(name) - 2) + name[-1]
        await callback_query.answer(f"💡 Hint: {hint_name}", show_alert=True)
