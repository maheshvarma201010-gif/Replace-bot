import time
from pyrogram import Client, filters
from pyrogram.types import Message
from bot.middlewares.admin_filter import admin_only
from bot.keyboards.inline import get_start_keyboard
from bot.core.conversation import conversation_manager

WELCOME_TEXT = (
    "<b>Welcome to Telegram Replace Editor Bot!</b> ✨\n\n"
    "I am an ultra-fast, production-ready bot capable of editing tens of thousands "
    "of channel message captions safely and efficiently.\n\n"
    "• Preserve link paths, formatting, entities, and reply markups.\n"
    "• High-speed async engine with FloodWait protection.\n"
    "• Fully resumeable state on crashes or interruptions.\n\n"
    "Click a button below or run <code>/batch</code> to start."
)

HELP_TEXT = (
    "<b>📖 Telegram Replace Editor Bot - Help & Usage</b>\n\n"
    "<b>Commands:</b>\n"
    "/start - Show welcome banner & main menu\n"
    "/batch - Begin batch replacement setup workflow\n"
    "/cancel - Cancel active workflow or active batch job\n"
    "/status - View current active batch processing status\n"
    "/ping - Check bot response speed\n"
    "/help - Display this help guide\n\n"
    "<b>Workflow Steps:</b>\n"
    "1. Send First Message Link (e.g., https://t.me/channel/100)\n"
    "2. Send Last Message Link (e.g., https://t.me/channel/500)\n"
    "3. Send all target strings to replace, then send <code>/done</code>\n"
    "4. Send replacement text/link\n"
    "5. Confirm summary to launch processing engine!"
)

def register_command_handlers(app: Client):

    @app.on_message(filters.command("start") & filters.private)
    async def start_command(client: Client, message: Message):
        await message.reply_text(
            WELCOME_TEXT,
            reply_markup=get_start_keyboard(),
            disable_web_page_preview=True
        )

    @app.on_message(filters.command("help") & filters.private)
    async def help_command(client: Client, message: Message):
        await message.reply_text(HELP_TEXT, disable_web_page_preview=True)

    @app.on_message(filters.command("ping") & filters.private)
    async def ping_command(client: Client, message: Message):
        start_t = time.time()
        msg = await message.reply_text("🏓 Pong...")
        delta = round((time.time() - start_t) * 1000, 2)
        await msg.edit_text(f"🏓 <b>Pong!</b> Response time: <code>{delta} ms</code>")

    @app.on_message(filters.command("cancel") & admin_only & filters.private)
    async def cancel_command(client: Client, message: Message):
        user_id = message.from_user.id
        conv_state = conversation_manager.get_state(user_id)

        # Check active batch job
        job_cancelled = client.batch_processor.cancel_job(user_id)

        if conv_state:
            conversation_manager.clear(user_id)
            await message.reply_text("❌ Batch setup workflow cancelled.")
        elif job_cancelled:
            await message.reply_text("⏳ Requesting active batch job cancellation...")
        else:
            await message.reply_text("ℹ️ No active setup workflow or running batch process.")

    @app.on_message(filters.command("status") & admin_only & filters.private)
    async def status_command(client: Client, message: Message):
        user_id = message.from_user.id
        if client.batch_processor.is_running(user_id):
            job = client.batch_processor.active_jobs[user_id]
            await message.reply_text(
                f"<b>📊 Active Batch Job Details:</b>\n\n"
                f"<b>Job ID:</b> <code>{job.job_id}</code>\n"
                f"<b>Chat ID:</b> <code>{job.chat_id}</code>\n"
                f"<b>Current Position:</b> {job.current_id} / {job.end_id}\n"
                f"<b>Processed:</b> {job.processed}\n"
                f"<b>Edited:</b> {job.edited}\n"
                f"<b>Skipped:</b> {job.skipped}\n"
                f"<b>Failed:</b> {job.failed}"
            )
        else:
            await message.reply_text("ℹ️ No active batch job running for your account.")

    @app.on_message(filters.command("batch") & admin_only & filters.private)
    async def batch_command(client: Client, message: Message):
        user_id = message.from_user.id
        if client.batch_processor.is_running(user_id):
            await message.reply_text("⚠️ You already have an active batch process running. Use /cancel to stop it.")
            return

        conversation_manager.set_step(user_id, "STEP_1_FIRST_LINK")
        await message.reply_text(
            "<b>Step 1</b>\n\n"
            "Send the <b>FIRST</b> Telegram channel message link.\n\n"
            "<i>Example:</i>\n"
            "<code>https://t.me/channel/100</code>",
            disable_web_page_preview=True
        )
