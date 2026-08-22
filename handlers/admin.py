from pyrogram import Client, filters
from pyrogram.types import Message
from config import config
from database.users import UsersDAO
from database.pokemon import PokemonDAO
from services.pokeapi import PokeAPIService
from services.spawn import SpawnService
from utils.logger import logger

def is_admin(user_id: int) -> bool:
    return user_id in config.ADMIN_IDS or user_id == config.OWNER_ID

def register_admin_handlers(app: Client):

    @app.on_message(filters.command("admin"))
    async def admin_panel(client: Client, message: Message):
        if not is_admin(message.from_user.id):
            return

        text = (
            "🛠️ **Admin Panel Commands**\n\n"
            "🔹 `/spawn` — Force spawn a Pokémon in current chat\n"
            "🔹 `/givepokemon <user_id> <pokemon_id/name>` — Give Pokémon to user\n"
            "🔹 `/removepokemon <instance_id>` — Remove Pokémon instance\n"
            "🔹 `/addcoins <user_id> <amount>` — Add coins to user\n"
            "🔹 `/removecoins <user_id> <amount>` — Remove coins from user\n"
            "🔹 `/additem <user_id> <item_key> <amount>` — Add item to user\n"
            "🔹 `/removeitem <user_id> <item_key> <amount>` — Remove item from user\n"
            "🔹 `/pokemon_on` — Turn on spawning in group\n"
            "🔹 `/pokemon_off` — Turn off spawning in group\n"
            "🔹 `/pokemon_settings` — View/Update group settings\n"
            "🔹 `/pokemon_stats` — Global bot statistics\n"
            "🔹 `/broadcast <message>` — Broadcast message to all users"
        )
        await message.reply_text(text)

    @app.on_message(filters.command("spawn"))
    async def force_spawn(client: Client, message: Message):
        if not is_admin(message.from_user.id):
            return

        pokeapi_service = PokeAPIService(client.db)
        spawn_service = SpawnService(client.db, pokeapi_service)

        spawn_doc = await spawn_service.spawn_in_chat(message.chat.id)
        if spawn_doc:
            from utils.keyboards import catch_keyboard
            shiny_text = "✨ SHINY " if spawn_doc.get("is_shiny") else ""
            caption = (
                f"🌲 **A wild {shiny_text}{spawn_doc['name']} appeared!**\n\n"
                f"❓ Can you catch it?\n"
                f"⭐ Rarity: {spawn_doc['rarity']}"
            )
            kb = catch_keyboard(spawn_doc["spawn_id"])
            if spawn_doc.get("artwork"):
                await message.reply_photo(photo=spawn_doc["artwork"], caption=caption, reply_markup=kb)
            else:
                await message.reply_text(caption, reply_markup=kb)

    @app.on_message(filters.command("givepokemon"))
    async def give_pokemon(client: Client, message: Message):
        if not is_admin(message.from_user.id):
            return

        if len(message.command) < 3:
            await message.reply_text("⚠️ Usage: `/givepokemon <user_id> <pokemon_id_or_name>`")
            return

        target_user_id = int(message.command[1])
        pokemon_key = message.command[2]

        pokeapi_service = PokeAPIService(client.db)
        poke_data = await pokeapi_service.get_pokemon_data(pokemon_key)

        if not poke_data:
            await message.reply_text("❌ Pokémon not found on PokéAPI.")
            return

        pokemon_dao = PokemonDAO(client.db)
        instance = await pokemon_dao.create_pokemon_instance(
            owner_id=target_user_id,
            pokemon_id=poke_data["pokemon_id"],
            name=poke_data["display_name"],
            base_stats=poke_data["base_stats"],
            types=poke_data["types"],
            moves=poke_data["moves"],
            is_shiny=False,
            level=10
        )

        await message.reply_text(f"✅ Gave **{poke_data['display_name']}** (ID: `{instance['instance_id']}`) to user `{target_user_id}`!")

    @app.on_message(filters.command("removepokemon"))
    async def remove_pokemon(client: Client, message: Message):
        if not is_admin(message.from_user.id):
            return

        if len(message.command) < 2:
            await message.reply_text("⚠️ Usage: `/removepokemon <instance_id>`")
            return

        instance_id = message.command[1]
        res = await client.db.pokemon_instances.delete_one({"instance_id": instance_id})
        if res.deleted_count > 0:
            await message.reply_text(f"✅ Removed Pokémon instance `{instance_id}`.")
        else:
            await message.reply_text(f"❌ Pokémon instance `{instance_id}` not found.")

    @app.on_message(filters.command("addcoins"))
    async def add_coins(client: Client, message: Message):
        if not is_admin(message.from_user.id):
            return

        if len(message.command) < 3:
            await message.reply_text("⚠️ Usage: `/addcoins <user_id> <amount>`")
            return

        target_user_id = int(message.command[1])
        amount = int(message.command[2])

        users_dao = UsersDAO(client.db)
        await users_dao.update_coins(target_user_id, amount)
        await message.reply_text(f"✅ Added {amount:,} coins to user `{target_user_id}`.")

    @app.on_message(filters.command("removecoins"))
    async def remove_coins(client: Client, message: Message):
        if not is_admin(message.from_user.id):
            return

        if len(message.command) < 3:
            await message.reply_text("⚠️ Usage: `/removecoins <user_id> <amount>`")
            return

        target_user_id = int(message.command[1])
        amount = int(message.command[2])

        users_dao = UsersDAO(client.db)
        await users_dao.update_coins(target_user_id, -amount)
        await message.reply_text(f"✅ Removed {amount:,} coins from user `{target_user_id}`.")

    @app.on_message(filters.command("additem"))
    async def add_item(client: Client, message: Message):
        if not is_admin(message.from_user.id):
            return

        if len(message.command) < 4:
            await message.reply_text("⚠️ Usage: `/additem <user_id> <item_key> <amount>`")
            return

        target_user_id = int(message.command[1])
        item_key = message.command[2]
        amount = int(message.command[3])

        await client.db.inventory.update_one(
            {"user_id": target_user_id},
            {"$inc": {f"items.{item_key}": amount}},
            upsert=True
        )
        await message.reply_text(f"✅ Added {amount}x `{item_key}` to user `{target_user_id}`.")

    @app.on_message(filters.command("removeitem"))
    async def remove_item(client: Client, message: Message):
        if not is_admin(message.from_user.id):
            return

        if len(message.command) < 4:
            await message.reply_text("⚠️ Usage: `/removeitem <user_id> <item_key> <amount>`")
            return

        target_user_id = int(message.command[1])
        item_key = message.command[2]
        amount = int(message.command[3])

        await client.db.inventory.update_one(
            {"user_id": target_user_id},
            {"$inc": {f"items.{item_key}": -amount}},
            upsert=True
        )
        await message.reply_text(f"✅ Removed {amount}x `{item_key}` from user `{target_user_id}`.")

    @app.on_message(filters.command("pokemon_on"))
    async def pokemon_on(client: Client, message: Message):
        spawn_service = SpawnService(client.db, PokeAPIService(client.db))
        await spawn_service.update_group_settings(message.chat.id, {"spawn_status": True})
        await message.reply_text("✅ Pokémon spawning ENABLED for this chat.")

    @app.on_message(filters.command("pokemon_off"))
    async def pokemon_off(client: Client, message: Message):
        spawn_service = SpawnService(client.db, PokeAPIService(client.db))
        await spawn_service.update_group_settings(message.chat.id, {"spawn_status": False})
        await message.reply_text("❌ Pokémon spawning DISABLED for this chat.")

    @app.on_message(filters.command("pokemon_settings"))
    async def pokemon_settings(client: Client, message: Message):
        spawn_service = SpawnService(client.db, PokeAPIService(client.db))
        group = await spawn_service.get_group_settings(message.chat.id)

        status_str = "ENABLED" if group.get("spawn_status", True) else "DISABLED"
        interval = group.get("spawn_interval", 10)
        rare = group.get("rare_probability", 0.10)
        leg = group.get("legendary_probability", 0.02)
        shiny = group.get("shiny_probability", 0.05)

        text = (
            f"⚙️ **Group Pokémon Settings**\n\n"
            f"🔹 Spawning: **{status_str}**\n"
            f"🔹 Message Interval: **{interval} messages**\n"
            f"🔹 Rare Chance: **{rare * 100}%**\n"
            f"🔹 Legendary Chance: **{leg * 100}%**\n"
            f"🔹 Shiny Chance: **{shiny * 100}%**"
        )
        await message.reply_text(text)

    @app.on_message(filters.command("pokemon_stats"))
    async def pokemon_stats(client: Client, message: Message):
        if not is_admin(message.from_user.id):
            return

        total_users = await client.db.users.count_documents({})
        total_pokemon = await client.db.pokemon_instances.count_documents({})
        total_battles = await client.db.battles.count_documents({})

        text = (
            f"📊 **Global Bot Statistics**\n\n"
            f"👤 **Total Users**: {total_users:,}\n"
            f"🐾 **Total Pokémon Caught**: {total_pokemon:,}\n"
            f"⚔️ **Total Battles Played**: {total_battles:,}"
        )
        await message.reply_text(text)

    @app.on_message(filters.command("broadcast"))
    async def broadcast(client: Client, message: Message):
        if not is_admin(message.from_user.id):
            return

        if len(message.command) < 2:
            await message.reply_text("⚠️ Usage: `/broadcast <message>`")
            return

        broadcast_msg = message.text.split(None, 1)[1]
        cursor = client.db.users.find({}, {"user_id": 1})

        sent = 0
        failed = 0
        async for doc in cursor:
            try:
                await client.send_message(doc["user_id"], f"📢 **Announcement**\n\n{broadcast_msg}")
                sent += 1
            except Exception:
                failed += 1

        await message.reply_text(f"📢 Broadcast finished.\n✅ Sent: {sent}\n❌ Failed: {failed}")
