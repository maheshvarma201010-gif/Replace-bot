from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery
from database.users import UsersDAO
from utils.keyboards import shop_keyboard
from utils.helpers import ITEM_PRICES, ITEM_NAME_MAP

def register_shop_handlers(app: Client):

    async def send_shop(client: Client, target_msg_or_cb, user_id: int):
        users_dao = UsersDAO(client.db)
        user = await users_dao.get_user(user_id)
        coins = user.get("coins", 0) if user else 0

        text = (
            f"🏪 **Pokémon Shop**\n\n"
            f"💰 **Your Balance**: {coins:,} Coins\n\n"
            "Select an item below to purchase:"
        )

        if isinstance(target_msg_or_cb, CallbackQuery):
            try:
                await target_msg_or_cb.message.edit_text(text, reply_markup=shop_keyboard())
            except Exception:
                await target_msg_or_cb.message.reply_text(text, reply_markup=shop_keyboard())
            await target_msg_or_cb.answer()
        else:
            await target_msg_or_cb.reply_text(text, reply_markup=shop_keyboard())

    @app.on_message(filters.command("shop"))
    async def shop_command(client: Client, message: Message):
        await send_shop(client, message, message.from_user.id)

    @app.on_callback_query(filters.regex("^menu_shop$"))
    async def shop_cb(client: Client, callback_query: CallbackQuery):
        await send_shop(client, callback_query, callback_query.from_user.id)

    @app.on_callback_query(filters.regex("^buy_(.+)$"))
    async def buy_item_cb(client: Client, callback_query: CallbackQuery):
        item_key = callback_query.matches[0].group(1)
        if item_key not in ITEM_PRICES:
            await callback_query.answer("Invalid item.", show_alert=True)
            return

        user_id = callback_query.from_user.id
        users_dao = UsersDAO(client.db)
        user = await users_dao.get_user(user_id)
        coins = user.get("coins", 0) if user else 0
        price = ITEM_PRICES[item_key]

        if coins < price:
            await callback_query.answer(f"❌ You don't have enough coins! Need {price:,} Coins.", show_alert=True)
            return

        # Deduct coins and update inventory
        await users_dao.update_coins(user_id, -price)
        await client.db.inventory.update_one(
            {"user_id": user_id},
            {"$inc": {f"items.{item_key}": 1}},
            upsert=True
        )

        item_name = ITEM_NAME_MAP.get(item_key, item_key)
        await callback_query.answer(f"🎉 Purchased 1x {item_name}!", show_alert=True)
        await send_shop(client, callback_query, user_id)
