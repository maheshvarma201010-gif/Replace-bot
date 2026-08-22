from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database.users import UsersDAO
from database.pokemon import PokemonDAO

def team_keyboard(user_pokemon: list, team_ids: list) -> InlineKeyboardMarkup:
    buttons = []
    for poke in user_pokemon:
        inst_id = poke["instance_id"]
        is_in_team = inst_id in team_ids
        icon = "✅ " if is_in_team else "➕ "
        text = f"{icon}{poke['name']} (Lv. {poke['level']})"
        buttons.append([InlineKeyboardButton(text, callback_data=f"toggle_team_{inst_id}")])

    buttons.append([InlineKeyboardButton("🏠 Menu", callback_data="menu_main")])
    return InlineKeyboardMarkup(buttons)

def register_team_handlers(app: Client):

    async def send_team_management(client: Client, target_msg_or_cb, user_id: int):
        users_dao = UsersDAO(client.db)
        pokemon_dao = PokemonDAO(client.db)

        user = await users_dao.get_user(user_id)
        if not user:
            user = await users_dao.create_user(user_id, "", "Trainer")

        team_ids = user.get("team", [])
        user_pokemon = await pokemon_dao.get_user_pokemon(user_id, limit=50)

        if not user_pokemon:
            msg = "🎒 **Team Management**\n\nYou don't have any Pokémon yet!"
            if isinstance(target_msg_or_cb, CallbackQuery):
                await target_msg_or_cb.message.edit_text(msg)
                await target_msg_or_cb.answer()
            else:
                await target_msg_or_cb.reply_text(msg)
            return

        text = (
            f"🎒 **My Team Management**\n\n"
            f"Select up to **6 Pokémon** for your battle team.\n"
            f"Currently selected: **{len(team_ids)}/6**\n\n"
            f"Click a Pokémon to add/remove it from your team:"
        )

        kb = team_keyboard(user_pokemon, team_ids)

        if isinstance(target_msg_or_cb, CallbackQuery):
            try:
                await target_msg_or_cb.message.edit_text(text, reply_markup=kb)
            except Exception:
                await target_msg_or_cb.message.reply_text(text, reply_markup=kb)
            await target_msg_or_cb.answer()
        else:
            await target_msg_or_cb.reply_text(text, reply_markup=kb)

    @app.on_message(filters.command("myteam"))
    async def myteam_command(client: Client, message: Message):
        await send_team_management(client, message, message.from_user.id)

    @app.on_callback_query(filters.regex("^toggle_team_(.+)$"))
    async def toggle_team_cb(client: Client, callback_query: CallbackQuery):
        inst_id = callback_query.matches[0].group(1)
        user_id = callback_query.from_user.id

        users_dao = UsersDAO(client.db)
        user = await users_dao.get_user(user_id)
        team_ids = user.get("team", [])

        if inst_id in team_ids:
            team_ids.remove(inst_id)
            await callback_query.answer("Removed from team!")
        else:
            if len(team_ids) >= 6:
                await callback_query.answer("⚠️ Your team can have a maximum of 6 Pokémon!", show_alert=True)
                return
            team_ids.append(inst_id)
            await callback_query.answer("Added to team!")

        await users_dao.set_user_team(user_id, team_ids)
        await send_team_management(client, callback_query, user_id)
