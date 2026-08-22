from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database.users import UsersDAO
from services.spawn import REGIONS

def region_keyboard(current_region: str) -> InlineKeyboardMarkup:
    buttons = []
    region_list = list(REGIONS.keys())
    row = []
    for r in region_list:
        prefix = "📍 " if r == current_region else ""
        row.append(InlineKeyboardButton(f"{prefix}{r}", callback_data=f"setreg_{r}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton("🏠 Menu", callback_data="menu_main")])
    return InlineKeyboardMarkup(buttons)

def register_region_handlers(app: Client):

    @app.on_message(filters.command("travel"))
    async def travel_command(client: Client, message: Message):
        users_dao = UsersDAO(client.db)
        user = await users_dao.get_user(message.from_user.id)
        if not user:
            user = await users_dao.create_user(message.from_user.id, message.from_user.username or "", message.from_user.first_name or "Trainer")

        curr_region = user.get("selected_region", "Kanto")
        text = (
            f"🗺️ **Pokémon World Travel**\n\n"
            f"📍 Current Region: **{curr_region}**\n\n"
            "Select a region to travel and catch Pokémon from:"
        )
        await message.reply_text(text, reply_markup=region_keyboard(curr_region))

    @app.on_callback_query(filters.regex("^setreg_(.+)$"))
    async def set_region_cb(client: Client, callback_query: CallbackQuery):
        new_region = callback_query.matches[0].group(1)
        if new_region not in REGIONS:
            await callback_query.answer("Invalid region.", show_alert=True)
            return

        user_id = callback_query.from_user.id
        users_dao = UsersDAO(client.db)
        await users_dao.set_selected_region(user_id, new_region)

        text = f"✈️ **Traveled to {new_region}!**\n\nYour selected region is now set to **{new_region}**."
        try:
            await callback_query.message.edit_text(text, reply_markup=region_keyboard(new_region))
        except Exception:
            await callback_query.message.reply_text(text, reply_markup=region_keyboard(new_region))
        await callback_query.answer(f"Traveled to {new_region}!")
