from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery
from database.trades import TradesDAO
from database.pokemon import PokemonDAO
from database.users import UsersDAO
from utils.keyboards import trade_request_keyboard, trade_action_keyboard, main_menu_keyboard

def register_trade_handlers(app: Client):

    @app.on_message(filters.command("trade"))
    async def trade_command(client: Client, message: Message):
        trades_dao = TradesDAO(client.db)
        sender_id = message.from_user.id
        sender_name = message.from_user.first_name or "Trainer"

        # Check existing active trade
        active_sender = await trades_dao.get_active_trade_for_user(sender_id)
        if active_sender:
            await message.reply_text("❌ You already have an active trade request or trade session!")
            return

        if not message.reply_to_message and len(message.command) < 2:
            await message.reply_text("⚠️ Usage: `/trade @username` or reply to a user's message with `/trade`")
            return

        target_user = None
        if message.reply_to_message:
            target_user = message.reply_to_message.from_user
        elif len(message.command) >= 2:
            target_username = message.command[1].replace("@", "")
            target_doc = await client.db.users.find_one({"username": target_username})
            if target_doc:
                target_user = type("User", (), {"id": target_doc["user_id"], "first_name": target_doc.get("name", "Trainer")})()

        if not target_user or target_user.id == sender_id:
            await message.reply_text("❌ Invalid user for trade request.")
            return

        active_target = await trades_dao.get_active_trade_for_user(target_user.id)
        if active_target:
            await message.reply_text(f"❌ {target_user.first_name} is already involved in a trade!")
            return

        trade_doc = await trades_dao.create_trade_request(
            sender_id=sender_id,
            sender_name=sender_name,
            receiver_id=target_user.id,
            receiver_name=target_user.first_name
        )

        text = (
            f"🤝 **Trade Request**\n\n"
            f"**{sender_name}** wants to trade with **{target_user.first_name}**.\n\n"
            f"Do you accept?"
        )

        await message.reply_text(text, reply_markup=trade_request_keyboard(trade_doc["trade_id"]))

    @app.on_callback_query(filters.regex("^trade_accept_(.+)$"))
    async def trade_accept_cb(client: Client, callback_query: CallbackQuery):
        trade_id = callback_query.matches[0].group(1)
        trades_dao = TradesDAO(client.db)
        trade_doc = await trades_dao.get_trade(trade_id)

        if not trade_doc or trade_doc["status"] != "pending_acceptance":
            await callback_query.answer("Trade request expired or invalid.", show_alert=True)
            return

        if callback_query.from_user.id != trade_doc["receiver_id"]:
            await callback_query.answer("⚠️ Only the target user can accept this request!", show_alert=True)
            return

        await trades_dao.accept_trade_request(trade_id)
        updated_trade = await trades_dao.get_trade(trade_id)
        await send_trade_status(client, callback_query, updated_trade)

    @app.on_callback_query(filters.regex("^trade_reject_(.+)$"))
    async def trade_reject_cb(client: Client, callback_query: CallbackQuery):
        trade_id = callback_query.matches[0].group(1)
        trades_dao = TradesDAO(client.db)
        trade_doc = await trades_dao.get_trade(trade_id)

        if not trade_doc or trade_doc["status"] != "pending_acceptance":
            await callback_query.answer("Trade request expired or invalid.", show_alert=True)
            return

        if callback_query.from_user.id != trade_doc["receiver_id"]:
            await callback_query.answer("⚠️ Only the target user can reject this request!", show_alert=True)
            return

        await trades_dao.cancel_trade(trade_id)
        await callback_query.message.edit_text("❌ Trade request rejected.")
        await callback_query.answer()

    async def send_trade_status(client: Client, target_msg_or_cb, trade_doc: dict):
        s_name = trade_doc["sender_name"]
        r_name = trade_doc["receiver_name"]

        s_poke = trade_doc["sender_pokemon"]["name"] if trade_doc.get("sender_pokemon") else "None selected"
        r_poke = trade_doc["receiver_pokemon"]["name"] if trade_doc.get("receiver_pokemon") else "None selected"

        s_conf = "✅ Confirmed" if trade_doc.get("sender_confirmed") else "⏳ Waiting"
        r_conf = "✅ Confirmed" if trade_doc.get("receiver_confirmed") else "⏳ Waiting"

        status_text = (
            f"🤝 **Trading Session**\n\n"
            f"👤 **{s_name}**:\n"
            f"🐾 Offered: **{s_poke}**\n"
            f"Status: {s_conf}\n\n"
            f"👤 **{r_name}**:\n"
            f"🐾 Offered: **{r_poke}**\n"
            f"Status: {r_conf}"
        )

        kb = trade_action_keyboard(trade_doc["trade_id"])

        if isinstance(target_msg_or_cb, CallbackQuery):
            try:
                await target_msg_or_cb.message.edit_text(status_text, reply_markup=kb)
            except Exception:
                await target_msg_or_cb.message.reply_text(status_text, reply_markup=kb)
            await target_msg_or_cb.answer()
        else:
            await target_msg_or_cb.reply_text(status_text, reply_markup=kb)

    @app.on_callback_query(filters.regex("^trade_select_(.+)$"))
    async def trade_select_pokemon_cb(client: Client, callback_query: CallbackQuery):
        trade_id = callback_query.matches[0].group(1)
        user_id = callback_query.from_user.id

        trades_dao = TradesDAO(client.db)
        trade_doc = await trades_dao.get_trade(trade_id)

        if not trade_doc or trade_doc["status"] != "active":
            await callback_query.answer("Trade session inactive.", show_alert=True)
            return

        if user_id not in [trade_doc["sender_id"], trade_doc["receiver_id"]]:
            await callback_query.answer("You are not part of this trade!", show_alert=True)
            return

        pokemon_dao = PokemonDAO(client.db)
        user_pokemon = await pokemon_dao.get_user_pokemon(user_id, limit=1)

        if not user_pokemon:
            await callback_query.answer("You have no Pokémon to offer!", show_alert=True)
            return

        offered = user_pokemon[0]
        await trades_dao.set_trade_pokemon(trade_id, user_id, offered)
        updated_trade = await trades_dao.get_trade(trade_id)
        await send_trade_status(client, callback_query, updated_trade)

    @app.on_callback_query(filters.regex("^trade_confirm_(.+)$"))
    async def trade_confirm_cb(client: Client, callback_query: CallbackQuery):
        trade_id = callback_query.matches[0].group(1)
        user_id = callback_query.from_user.id

        trades_dao = TradesDAO(client.db)
        trade_doc = await trades_dao.get_trade(trade_id)

        if not trade_doc or trade_doc["status"] != "active":
            await callback_query.answer("Trade session inactive.", show_alert=True)
            return

        if user_id not in [trade_doc["sender_id"], trade_doc["receiver_id"]]:
            await callback_query.answer("You are not part of this trade!", show_alert=True)
            return

        if not trade_doc.get("sender_pokemon") or not trade_doc.get("receiver_pokemon"):
            await callback_query.answer("Both trainers must select a Pokémon before confirming!", show_alert=True)
            return

        res = await trades_dao.confirm_trade(trade_id, user_id)
        if res["both_confirmed"]:
            # Swap ownership atomically
            pokemon_dao = PokemonDAO(client.db)
            s_poke_id = trade_doc["sender_pokemon"]["instance_id"]
            r_poke_id = trade_doc["receiver_pokemon"]["instance_id"]

            await pokemon_dao.update_owner(s_poke_id, trade_doc["receiver_id"])
            await pokemon_dao.update_owner(r_poke_id, trade_doc["sender_id"])
            await trades_dao.complete_trade(trade_id)

            success_text = (
                f"🎉 **TRADE COMPLETED!** 🎉\n\n"
                f"👤 **{trade_doc['sender_name']}** received **{trade_doc['receiver_pokemon']['name']}**!\n"
                f"👤 **{trade_doc['receiver_name']}** received **{trade_doc['sender_pokemon']['name']}**!"
            )
            await callback_query.message.edit_text(success_text)
            await callback_query.answer("Trade completed!")
        else:
            updated_trade = await trades_dao.get_trade(trade_id)
            await send_trade_status(client, callback_query, updated_trade)

    @app.on_callback_query(filters.regex("^trade_cancel_(.+)$"))
    async def trade_cancel_cb(client: Client, callback_query: CallbackQuery):
        trade_id = callback_query.matches[0].group(1)
        trades_dao = TradesDAO(client.db)
        await trades_dao.cancel_trade(trade_id)
        await callback_query.message.edit_text("❌ Trade session cancelled.")
        await callback_query.answer("Trade cancelled.")
