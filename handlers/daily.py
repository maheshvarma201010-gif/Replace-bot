import time
from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery
from database.users import UsersDAO
from utils.keyboards import main_menu_keyboard

COOLDOWN_SECONDS = 24 * 3600 # 24 hours

def register_daily_handlers(app: Client):

    async def process_daily_reward(client: Client, target_msg_or_cb, user_id: int):
        users_dao = UsersDAO(client.db)
        user = await users_dao.get_user(user_id)

        if not user:
            user = await users_dao.create_user(
                user_id,
                getattr(target_msg_or_cb.from_user, "username", "") or "",
                getattr(target_msg_or_cb.from_user, "first_name", "Trainer")
            )

        last_claim = user.get("daily_reward_time", 0)
        now = time.time()
        elapsed = now - last_claim

        if elapsed < COOLDOWN_SECONDS:
            remaining = int(COOLDOWN_SECONDS - elapsed)
            hours = remaining // 3600
            minutes = (remaining % 3600) // 60
            text = f"⏳ **Daily Reward Cooldown**\n\nYou have already claimed your daily reward!\nCome back in **{hours}h {minutes}m**."

            if isinstance(target_msg_or_cb, CallbackQuery):
                await target_msg_or_cb.answer(f"Come back in {hours}h {minutes}m!", show_alert=True)
            else:
                await target_msg_or_cb.reply_text(text)
            return

        # Grant reward: 500 Coins, 100 XP, 2 Poké Balls
        await users_dao.update_coins(user_id, 500)
        await users_dao.add_xp(user_id, 100)

        # Update timestamp
        await client.db.users.update_one(
            {"user_id": user_id},
            {"$set": {"daily_reward_time": now}}
        )

        # Add Poké Balls
        await client.db.inventory.update_one(
            {"user_id": user_id},
            {"$inc": {"items.poke_ball": 2}},
            upsert=True
        )

        reward_text = (
            "🎁 **Daily Reward Claimed!**\n\n"
            "💰 **+500 Coins**\n"
            "🔴 **+2 Poké Balls**\n"
            "✨ **+100 XP**\n\n"
            "Check back again in 24 hours!"
        )

        if isinstance(target_msg_or_cb, CallbackQuery):
            try:
                await target_msg_or_cb.message.edit_text(reward_text, reply_markup=main_menu_keyboard())
            except Exception:
                await target_msg_or_cb.message.reply_text(reward_text, reply_markup=main_menu_keyboard())
            await target_msg_or_cb.answer("Reward claimed!")
        else:
            await target_msg_or_cb.reply_text(reward_text, reply_markup=main_menu_keyboard())

    @app.on_message(filters.command("daily"))
    async def daily_command(client: Client, message: Message):
        await process_daily_reward(client, message, message.from_user.id)

    @app.on_callback_query(filters.regex("^menu_daily$"))
    async def daily_cb(client: Client, callback_query: CallbackQuery):
        await process_daily_reward(client, callback_query, callback_query.from_user.id)
