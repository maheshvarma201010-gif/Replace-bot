from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery
from database.battles import BattlesDAO
from database.pokemon import PokemonDAO
from database.users import UsersDAO
from services.pokeapi import PokeAPIService
from services.battle import BattleEngine
from utils.keyboards import battle_actions_keyboard, battle_moves_keyboard
from utils.logger import logger

def register_battle_handlers(app: Client):

    @app.on_message(filters.command("battle"))
    async def battle_command(client: Client, message: Message):
        battles_dao = BattlesDAO(client.db)
        pokemon_dao = PokemonDAO(client.db)

        sender_id = message.from_user.id
        sender_name = message.from_user.first_name or "Trainer"

        # Check sender's active battle
        active_sender = await battles_dao.get_active_battle_for_user(sender_id)
        if active_sender:
            await message.reply_text("❌ You are already in an active battle!")
            return

        # Check target user
        if not message.reply_to_message and len(message.command) < 2:
            await message.reply_text("⚠️ Usage: `/battle @username` or reply to a user's message with `/battle`")
            return

        target_user = None
        if message.reply_to_message:
            target_user = message.reply_to_message.from_user
        elif len(message.command) >= 2:
            # Look up target in database
            target_username = message.command[1].replace("@", "")
            target_doc = await client.db.users.find_one({"username": target_username})
            if target_doc:
                target_user = type("User", (), {"id": target_doc["user_id"], "first_name": target_doc.get("name", "Trainer")})()

        if not target_user or target_user.id == sender_id:
            await message.reply_text("❌ Invalid opponent. Target user not found or cannot battle yourself.")
            return

        # Check target active battle
        active_target = await battles_dao.get_active_battle_for_user(target_user.id)
        if active_target:
            await message.reply_text(f"❌ {target_user.first_name} is already in a battle!")
            return

        # Get top Pokémon for both users
        p1_pokemon_list = await pokemon_dao.get_user_pokemon(sender_id, limit=1)
        p2_pokemon_list = await pokemon_dao.get_user_pokemon(target_user.id, limit=1)

        if not p1_pokemon_list:
            await message.reply_text("❌ You need at least 1 Pokémon to battle!")
            return

        if not p2_pokemon_list:
            await message.reply_text(f"❌ {target_user.first_name} doesn't have any Pokémon to battle!")
            return

        battle_doc = await battles_dao.create_battle(
            player1_id=sender_id,
            player1_name=sender_name,
            player1_pokemon=p1_pokemon_list[0],
            player2_id=target_user.id,
            player2_name=target_user.first_name,
            player2_pokemon=p2_pokemon_list[0]
        )

        await send_battle_status(client, message, battle_doc)

    async def send_battle_status(client: Client, target_msg_or_cb, battle_doc: dict):
        p1 = battle_doc["player1"]
        p2 = battle_doc["player2"]
        turn_id = battle_doc["current_turn"]

        p1_poke = p1["active_pokemon"]
        p2_poke = p2["active_pokemon"]

        current_turn_name = p1["name"] if turn_id == p1["id"] else p2["name"]

        log_lines = "\n".join(battle_doc.get("log", [])[-3:])

        status_text = (
            f"⚔️ **Pokémon Battle**\n\n"
            f"👤 **{p1['name']}**\n"
            f"⚡ {p1_poke['name']} (Lv. {p1_poke['level']})\n"
            f"❤️ HP: {p1['hp']}/{p1['max_hp']}\n\n"
            f"VS\n\n"
            f"👤 **{p2['name']}**\n"
            f"🔥 {p2_poke['name']} (Lv. {p2_poke['level']})\n"
            f"❤️ HP: {p2['hp']}/{p2['max_hp']}\n\n"
            f"📝 **Battle Log**:\n{log_lines}\n\n"
            f"👉 **Current Turn**: {current_turn_name}"
        )

        kb = battle_actions_keyboard(battle_doc["battle_id"], turn_id)

        if isinstance(target_msg_or_cb, CallbackQuery):
            try:
                await target_msg_or_cb.message.edit_text(status_text, reply_markup=kb)
            except Exception:
                await target_msg_or_cb.message.reply_text(status_text, reply_markup=kb)
            await target_msg_or_cb.answer()
        else:
            await target_msg_or_cb.reply_text(status_text, reply_markup=kb)

    @app.on_callback_query(filters.regex("^b_atk_(.+)_(\\d+)$"))
    async def battle_attack_menu_cb(client: Client, callback_query: CallbackQuery):
        battle_id = callback_query.matches[0].group(1)
        expected_user_id = int(callback_query.matches[0].group(2))
        user_id = callback_query.from_user.id

        if user_id != expected_user_id:
            await callback_query.answer("⚠️ It's not your turn!", show_alert=True)
            return

        battles_dao = BattlesDAO(client.db)
        battle_doc = await battles_dao.get_battle(battle_id)

        if not battle_doc or battle_doc["status"] != "active":
            await callback_query.answer("Battle finished or expired.", show_alert=True)
            return

        p_data = battle_doc["player1"] if user_id == battle_doc["player1"]["id"] else battle_doc["player2"]
        moves = p_data["active_pokemon"].get("moves", ["tackle", "quick-attack"])[:4]

        kb = battle_moves_keyboard(battle_id, user_id, moves)
        await callback_query.message.edit_reply_markup(reply_markup=kb)
        await callback_query.answer()

    @app.on_callback_query(filters.regex("^b_back_(.+)_(\\d+)$"))
    async def battle_back_cb(client: Client, callback_query: CallbackQuery):
        battle_id = callback_query.matches[0].group(1)
        expected_user_id = int(callback_query.matches[0].group(2))

        if callback_query.from_user.id != expected_user_id:
            await callback_query.answer("⚠️ It's not your turn!", show_alert=True)
            return

        battles_dao = BattlesDAO(client.db)
        battle_doc = await battles_dao.get_battle(battle_id)
        if battle_doc and battle_doc["status"] == "active":
            await send_battle_status(client, callback_query, battle_doc)
        else:
            await callback_query.answer("Battle inactive.", show_alert=True)

    @app.on_callback_query(filters.regex("^b_sw_(.+)_(\\d+)$"))
    async def battle_switch_cb(client: Client, callback_query: CallbackQuery):
        battle_id = callback_query.matches[0].group(1)
        expected_user_id = int(callback_query.matches[0].group(2))
        user_id = callback_query.from_user.id

        if user_id != expected_user_id:
            await callback_query.answer("⚠️ It's not your turn!", show_alert=True)
            return

        battles_dao = BattlesDAO(client.db)
        battle_doc = await battles_dao.get_battle(battle_id)

        if not battle_doc or battle_doc["status"] != "active":
            await callback_query.answer("Battle finished or expired.", show_alert=True)
            return

        pokemon_dao = PokemonDAO(client.db)
        user_pokemon = await pokemon_dao.get_user_pokemon(user_id, limit=5)

        if len(user_pokemon) <= 1:
            await callback_query.answer("You don't have any other Pokémon to switch to!", show_alert=True)
            return

        # Switch to second Pokémon
        is_p1 = (user_id == battle_doc["player1"]["id"])
        key = "player1" if is_p1 else "player2"
        current_active = battle_doc[key]["active_pokemon"]["instance_id"]

        next_poke = user_pokemon[1] if user_pokemon[0]["instance_id"] == current_active else user_pokemon[0]

        logs = battle_doc.get("log", [])
        logs.append(f"🔄 {battle_doc[key]['name']} switched to **{next_poke['name']}**!")

        next_turn = battle_doc["player2"]["id"] if is_p1 else battle_doc["player1"]["id"]

        await battles_dao.update_battle(battle_id, {
            f"{key}.active_pokemon": next_poke,
            f"{key}.hp": next_poke["stats"]["hp"],
            f"{key}.max_hp": next_poke["stats"]["hp"],
            "current_turn": next_turn,
            "log": logs
        })

        updated_battle = await battles_dao.get_battle(battle_id)
        await send_battle_status(client, callback_query, updated_battle)

    @app.on_callback_query(filters.regex("^b_move_(.+)_(\\d+)_(.+)$"))
    async def battle_execute_move_cb(client: Client, callback_query: CallbackQuery):
        battle_id = callback_query.matches[0].group(1)
        user_id = int(callback_query.matches[0].group(2))
        move_name = callback_query.matches[0].group(3)

        if callback_query.from_user.id != user_id:
            await callback_query.answer("⚠️ It's not your turn!", show_alert=True)
            return

        battles_dao = BattlesDAO(client.db)
        battle_doc = await battles_dao.get_battle(battle_id)

        if not battle_doc or battle_doc["status"] != "active":
            await callback_query.answer("Battle finished or expired.", show_alert=True)
            return

        is_p1 = (user_id == battle_doc["player1"]["id"])
        attacker_key = "player1" if is_p1 else "player2"
        defender_key = "player2" if is_p1 else "player1"

        attacker = battle_doc[attacker_key]
        defender = battle_doc[defender_key]

        pokeapi_service = PokeAPIService(client.db)
        engine = BattleEngine(pokeapi_service)

        dmg_res = await engine.calculate_damage(
            attacker=attacker["active_pokemon"],
            defender=defender["active_pokemon"],
            move_name=move_name,
            is_defender_defending=defender.get("defending", False)
        )

        damage = dmg_res["damage"]
        new_hp = max(0, defender["hp"] - damage)

        eff_str = ""
        if dmg_res["effectiveness"] > 1.0:
            eff_str = " (It's super effective!)"
        elif dmg_res["effectiveness"] < 1.0 and dmg_res["effectiveness"] > 0:
            eff_str = " (It's not very effective...)"

        crit_str = " 💥 CRITICAL HIT!" if dmg_res["is_crit"] else ""

        log_msg = f"⚡ {attacker['name']}'s {attacker['active_pokemon']['name']} used **{move_name.capitalize()}** for {damage} dmg!{eff_str}{crit_str}"

        updated_logs = battle_doc.get("log", [])
        updated_logs.append(log_msg)

        # Check defeat
        if new_hp <= 0:
            # Battle ends
            await battles_dao.finish_battle(battle_id, winner_id=attacker["id"], loser_id=defender["id"])

            users_dao = UsersDAO(client.db)
            await users_dao.update_stats(attacker["id"], won=True)
            await users_dao.update_stats(defender["id"], won=False)
            await users_dao.update_coins(attacker["id"], 250)
            await users_dao.add_xp(attacker["id"], 100)

            win_text = (
                f"🎉 **BATTLE FINISHED!** 🎉\n\n"
                f"🏆 **Winner**: {attacker['name']}!\n"
                f"💰 **Payout**: +250 Coins & +100 XP\n\n"
                f"⚡ {defender['name']}'s {defender['active_pokemon']['name']} fainted!"
            )
            await callback_query.message.edit_text(win_text)
            await callback_query.answer("Battle ended!")
            return

        # Turn switches
        next_turn = defender["id"]
        update_fields = {
            f"{defender_key}.hp": new_hp,
            f"{defender_key}.defending": False,
            "current_turn": next_turn,
            "log": updated_logs
        }

        await battles_dao.update_battle(battle_id, update_fields)
        updated_battle = await battles_dao.get_battle(battle_id)
        await send_battle_status(client, callback_query, updated_battle)

    @app.on_callback_query(filters.regex("^b_def_(.+)_(\\d+)$"))
    async def battle_defend_cb(client: Client, callback_query: CallbackQuery):
        battle_id = callback_query.matches[0].group(1)
        user_id = int(callback_query.matches[0].group(2))

        if callback_query.from_user.id != user_id:
            await callback_query.answer("⚠️ It's not your turn!", show_alert=True)
            return

        battles_dao = BattlesDAO(client.db)
        battle_doc = await battles_dao.get_battle(battle_id)

        if not battle_doc or battle_doc["status"] != "active":
            await callback_query.answer("Battle finished.", show_alert=True)
            return

        is_p1 = (user_id == battle_doc["player1"]["id"])
        key = "player1" if is_p1 else "player2"
        next_turn = battle_doc["player2"]["id"] if is_p1 else battle_doc["player1"]["id"]

        logs = battle_doc.get("log", [])
        logs.append(f"🛡️ {battle_doc[key]['name']} is bracing for impact (Defending)!")

        await battles_dao.update_battle(battle_id, {
            f"{key}.defending": True,
            "current_turn": next_turn,
            "log": logs
        })

        updated_battle = await battles_dao.get_battle(battle_id)
        await send_battle_status(client, callback_query, updated_battle)

    @app.on_callback_query(filters.regex("^b_run_(.+)_(\\d+)$"))
    async def battle_run_cb(client: Client, callback_query: CallbackQuery):
        battle_id = callback_query.matches[0].group(1)
        user_id = int(callback_query.matches[0].group(2))

        battles_dao = BattlesDAO(client.db)
        battle_doc = await battles_dao.get_battle(battle_id)

        if not battle_doc or battle_doc["status"] != "active":
            await callback_query.answer("Battle finished.", show_alert=True)
            return

        is_p1 = (user_id == battle_doc["player1"]["id"])
        winner_id = battle_doc["player2"]["id"] if is_p1 else battle_doc["player1"]["id"]

        await battles_dao.finish_battle(battle_id, winner_id=winner_id, loser_id=user_id)
        await callback_query.message.edit_text(f"🏃 {callback_query.from_user.first_name} fled from battle!")
        await callback_query.answer("You fled!")
