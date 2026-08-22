from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from config import config
from utils.logger import logger

def is_owner(user_id: int) -> bool:
    return user_id == config.OWNER_ID or (config.OWNER_ID == 0 and user_id in config.ADMIN_IDS)

def is_admin(user_id: int) -> bool:
    return user_id in config.ADMIN_IDS or is_owner(user_id)

def panel_main_keyboard(is_user_owner: bool) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton("👨‍💼 Admins", callback_data="panel_admins"),
            InlineKeyboardButton("👥 Auth Groups", callback_data="panel_auth_groups")
        ],
        [
            InlineKeyboardButton("📊 Bot Stats", callback_data="panel_stats"),
            InlineKeyboardButton("❌ Close", callback_data="panel_close")
        ]
    ]
    return InlineKeyboardMarkup(buttons)

def register_panel_handlers(app: Client):

    @app.on_message(filters.command("panel"))
    async def panel_command(client: Client, message: Message):
        user_id = message.from_user.id
        if not is_admin(user_id):
            await message.reply_text("❌ Only admins or the bot owner can access the panel.")
            return

        text = (
            "⚙️ **Admin & Control Panel**\n\n"
            "Select an option below to manage Admins, Authorized Groups, and System Settings:"
        )
        await message.reply_text(text, reply_markup=panel_main_keyboard(is_owner(user_id)))

    @app.on_callback_query(filters.regex("^panel_main$"))
    async def panel_main_cb(client: Client, callback_query: CallbackQuery):
        user_id = callback_query.from_user.id
        if not is_admin(user_id):
            await callback_query.answer("Unauthorized.", show_alert=True)
            return

        text = (
            "⚙️ **Admin & Control Panel**\n\n"
            "Select an option below to manage Admins, Authorized Groups, and System Settings:"
        )
        await callback_query.message.edit_text(text, reply_markup=panel_main_keyboard(is_owner(user_id)))
        await callback_query.answer()

    @app.on_callback_query(filters.regex("^panel_admins$"))
    async def panel_admins_cb(client: Client, callback_query: CallbackQuery):
        user_id = callback_query.from_user.id
        if not is_admin(user_id):
            await callback_query.answer("Unauthorized.", show_alert=True)
            return

        # Fetch extra admins from DB
        db_admins = await client.db.admins.find({}).to_list(100)
        admin_ids = set(config.ADMIN_IDS)
        for d in db_admins:
            admin_ids.add(d["user_id"])

        admin_list_str = "\n".join([f"• `{a}`" for a in admin_ids]) or "None"

        text = (
            f"👨‍💼 **Existing Admins**\n\n"
            f"👑 **Owner**: `{config.OWNER_ID}`\n\n"
            f"🛡️ **Admins**:\n{admin_list_str}"
        )

        buttons = []
        if is_owner(user_id):
            buttons.append([InlineKeyboardButton("➕ Add Admin", callback_data="panel_add_admin")])
        buttons.append([InlineKeyboardButton("🔙 Back", callback_data="panel_main")])

        await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons))
        await callback_query.answer()

    @app.on_callback_query(filters.regex("^panel_add_admin$"))
    async def panel_add_admin_cb(client: Client, callback_query: CallbackQuery):
        user_id = callback_query.from_user.id
        if not is_owner(user_id):
            await callback_query.answer("❌ Only the Bot Owner can add new admins!", show_alert=True)
            return

        await callback_query.message.edit_text(
            "➕ **Add Admin**\n\n"
            "To add a new admin, use the command:\n"
            "`/addadmin <user_id>`",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="panel_admins")]])
        )
        await callback_query.answer()

    @app.on_message(filters.command("addadmin"))
    async def add_admin_cmd(client: Client, message: Message):
        if not is_owner(message.from_user.id):
            await message.reply_text("❌ Only the Bot Owner can add new admins!")
            return

        if len(message.command) < 2:
            await message.reply_text("⚠️ Usage: `/addadmin <user_id>`")
            return

        new_admin_id = int(message.command[1])
        if new_admin_id not in config.ADMIN_IDS:
            config.ADMIN_IDS.append(new_admin_id)

        await client.db.admins.update_one(
            {"user_id": new_admin_id},
            {"$set": {"user_id": new_admin_id}},
            upsert=True
        )

        await message.reply_text(f"✅ Added user `{new_admin_id}` as an Admin!")

    @app.on_callback_query(filters.regex("^panel_auth_groups$"))
    async def panel_auth_groups_cb(client: Client, callback_query: CallbackQuery):
        user_id = callback_query.from_user.id
        if not is_admin(user_id):
            await callback_query.answer("Unauthorized.", show_alert=True)
            return

        auth_docs = await client.db.auth_groups.find({}).to_list(100)
        group_list_str = "\n".join([f"• `{g['chat_id']}` ({g.get('title', 'Group')})" for g in auth_docs]) or "None"

        text = (
            f"👥 **Authorized Groups**\n\n"
            f"The bot works and accepts challenges in authorized groups:\n\n"
            f"{group_list_str}"
        )

        buttons = [
            [InlineKeyboardButton("➕ Add Current Group", callback_data="panel_add_group")],
            [InlineKeyboardButton("🔙 Back", callback_data="panel_main")]
        ]

        await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons))
        await callback_query.answer()

    @app.on_callback_query(filters.regex("^panel_add_group$"))
    async def panel_add_group_cb(client: Client, callback_query: CallbackQuery):
        user_id = callback_query.from_user.id
        if not is_admin(user_id):
            await callback_query.answer("Unauthorized.", show_alert=True)
            return

        chat = callback_query.message.chat
        await client.db.auth_groups.update_one(
            {"chat_id": chat.id},
            {"$set": {"chat_id": chat.id, "title": chat.title or "Group"}},
            upsert=True
        )

        await callback_query.answer("✅ Current group added to Authorized Groups!", show_alert=True)
        await panel_auth_groups_cb(client, callback_query)

    @app.on_message(filters.command("addgroup"))
    async def add_group_cmd(client: Client, message: Message):
        if not is_admin(message.from_user.id):
            return

        chat_id = message.chat.id if len(message.command) < 2 else int(message.command[1])
        title = message.chat.title if len(message.command) < 2 else f"Group {chat_id}"

        await client.db.auth_groups.update_one(
            {"chat_id": chat_id},
            {"$set": {"chat_id": chat_id, "title": title}},
            upsert=True
        )

        await message.reply_text(f"✅ Group `{chat_id}` added to Authorized Groups!")

    @app.on_callback_query(filters.regex("^panel_stats$"))
    async def panel_stats_cb(client: Client, callback_query: CallbackQuery):
        if not is_admin(callback_query.from_user.id):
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

        buttons = [[InlineKeyboardButton("🔙 Back", callback_data="panel_main")]]
        await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons))
        await callback_query.answer()

    @app.on_callback_query(filters.regex("^panel_close$"))
    async def panel_close_cb(client: Client, callback_query: CallbackQuery):
        await callback_query.message.delete()
        await callback_query.answer()
