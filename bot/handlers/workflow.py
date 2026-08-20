import uuid
from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery
from bot.middlewares.admin_filter import admin_only
from bot.core.conversation import conversation_manager
from bot.utils.helpers import parse_telegram_link
from bot.keyboards.inline import get_confirm_keyboard, get_start_keyboard, get_back_keyboard
from bot.commands.general import WELCOME_TEXT, HELP_TEXT
from bot.services.batch_engine import BatchJob

def register_batch_workflow_handlers(app: Client):

    @app.on_callback_query()
    async def callback_handler(client: Client, callback_query: CallbackQuery):
        data = callback_query.data
        user_id = callback_query.from_user.id

        if data == "btn_batch_start":
            if not await admin_only(None, client, callback_query):
                await callback_query.answer("🔒 Admin authorization required.", show_alert=True)
                return
            conversation_manager.set_step(user_id, "STEP_1_FIRST_LINK")
            await callback_query.message.reply_text(
                "<b>Step 1</b>\n\n"
                "Send the <b>FIRST</b> Telegram channel message link.\n\n"
                "<i>Example:</i>\n"
                "<code>https://t.me/channel/100</code>",
                disable_web_page_preview=True
            )
            await callback_query.answer()

        elif data == "btn_help":
            await callback_query.message.edit_text(
                HELP_TEXT,
                reply_markup=get_back_keyboard(),
                disable_web_page_preview=True
            )
            await callback_query.answer()

        elif data == "btn_main_menu":
            await callback_query.message.edit_text(
                WELCOME_TEXT,
                reply_markup=get_start_keyboard(),
                disable_web_page_preview=True
            )
            await callback_query.answer()

        elif data == "confirm_cancel_batch":
            conversation_manager.clear(user_id)
            await callback_query.message.edit_text("❌ Batch operation cancelled.")
            await callback_query.answer()

        elif data == "confirm_start_batch":
            conv_state = conversation_manager.get_state(user_id)
            if not conv_state or conv_state.get("step") != "STEP_5_CONFIRM":
                await callback_query.answer("⚠️ Session expired or invalid state.", show_alert=True)
                return

            status_msg = await callback_query.message.edit_text("🚀 Initializing Batch Processing Engine...")
            job_id = str(uuid.uuid4())[:8]

            job = BatchJob(
                job_id=job_id,
                user_id=user_id,
                chat_id=conv_state["chat_id"],
                start_id=conv_state["start_id"],
                end_id=conv_state["end_id"],
                targets=conv_state["targets"],
                replacement=conv_state["replacement"],
                status_chat_id=status_msg.chat.id,
                status_message_id=status_msg.id
            )

            conversation_manager.clear(user_id)
            await callback_query.answer()

            # Launch async batch engine task in background
            client.loop.create_task(client.batch_processor.run_batch(client, job))

    @app.on_message(admin_only & filters.private & ~filters.command(["start", "help", "cancel", "batch", "status", "ping"]))
    async def workflow_message_handler(client: Client, message: Message):
        user_id = message.from_user.id
        conv_state = conversation_manager.get_state(user_id)

        if not conv_state:
            return

        step = conv_state.get("step")
        text = message.text.strip() if message.text else ""

        # Step 1: First Link
        if step == "STEP_1_FIRST_LINK":
            parsed = parse_telegram_link(text)
            if not parsed:
                await message.reply_text("❌ Invalid Telegram channel message link! Please send a valid link like <code>https://t.me/channel/100</code>.")
                return

            chat_id, first_msg_id = parsed
            conversation_manager.set_step(user_id, "STEP_2_LAST_LINK", {
                "chat_id": chat_id,
                "first_link": text,
                "start_id": first_msg_id
            })

            await message.reply_text(
                "<b>Step 2</b>\n\n"
                "Send the <b>LAST</b> Telegram channel message link.\n\n"
                "<i>Example:</i>\n"
                "<code>https://t.me/channel/500</code>",
                disable_web_page_preview=True
            )

        # Step 2: Last Link
        elif step == "STEP_2_LAST_LINK":
            parsed = parse_telegram_link(text)
            if not parsed:
                await message.reply_text("❌ Invalid Telegram channel message link! Please send a valid link like <code>https://t.me/channel/500</code>.")
                return

            chat_id, last_msg_id = parsed
            if chat_id != conv_state["chat_id"]:
                await message.reply_text("❌ Both message links must belong to the exact same channel or group!")
                return

            conversation_manager.set_step(user_id, "STEP_3_COLLECT_TARGETS", {
                "end_id": last_msg_id,
                "last_link": text
            })

            await message.reply_text(
                "<b>Step 3</b>\n\n"
                "Send everything you want to replace.\n\n"
                "<i>Supported:</i> URLs, Domains, Links, Words, Sentences, Usernames, Mentions, Hashtags, Emoji, Special symbols, any text.\n\n"
                "Send target strings one by one (or multi-line). Store every message until you send <code>/done</code>.",
                disable_web_page_preview=True
            )

        # Step 3: Collect Targets until /done
        elif step == "STEP_3_COLLECT_TARGETS":
            if text == "/done":
                targets = conv_state.get("targets", [])
                if not targets:
                    await message.reply_text("⚠️ You haven't sent any target items to replace yet! Send text/urls or type <code>/done</code>.")
                    return

                conversation_manager.set_step(user_id, "STEP_4_REPLACEMENT")
                await message.reply_text(
                    "<b>Step 4</b>\n\n"
                    "Now send the replacement value.\n\n"
                    "<i>Example:</i>\n"
                    "<code>https://anizoneflix-u00w.onrender.com</code>",
                    disable_web_page_preview=True
                )
            else:
                # Add line items or whole text
                lines = [line.strip() for line in text.split("\n") if line.strip()]
                for line in lines:
                    conversation_manager.add_target(user_id, line)

                current_count = len(conv_state.get("targets", []))
                await message.reply_text(f"✅ Added {len(lines)} target(s). Total collected: <b>{current_count}</b>. Send more or type <code>/done</code>.")

        # Step 4: Replacement Value
        elif step == "STEP_4_REPLACEMENT":
            if not text:
                await message.reply_text("❌ Please send a valid replacement text or URL.")
                return

            conversation_manager.set_step(user_id, "STEP_5_CONFIRM", {
                "replacement": text
            })

            targets = conv_state.get("targets", [])
            targets_formatted = "\n".join([f"• <code>{t}</code>" for t in targets])

            start_id = conv_state["start_id"]
            end_id = conv_state["end_id"]

            summary_text = (
                "<b>📋 Batch Operation Confirmation</b>\n\n"
                f"<b>Range:</b>\n{start_id} → {end_id}\n\n"
                f"<b>Collected Targets ({len(targets)}):</b>\n{targets_formatted}\n\n"
                f"<b>Replace With:</b>\n<code>{text}</code>\n\n"
                "Ready to begin caption replacements?"
            )

            await message.reply_text(
                summary_text,
                reply_markup=get_confirm_keyboard(),
                disable_web_page_preview=True
            )
