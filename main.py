import asyncio
import signal
import sys
from pyrogram import Client
from config import config
from bot.database.mongo import Database
from bot.services.batch_engine import BatchProcessor
from bot.services.health_server import start_health_server
from bot.commands.general import register_command_handlers
from bot.handlers.workflow import register_batch_workflow_handlers
from bot.utils.logger import logger
from bot.utils.helpers import START_BANNER

class TelegramReplaceBot:
    def __init__(self):
        config.validate()

        self.app = Client(
            name="telegram_replace_editor_bot",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            bot_token=config.BOT_TOKEN,
            workers=config.CONCURRENCY,
            in_memory=True
        )

        self.db = Database(config.MONGO_URI, config.DATABASE_NAME)
        self.batch_processor = BatchProcessor(self.db)
        self.health_runner = None

        # Bind dependencies to client instance
        self.app.db = self.db
        self.app.batch_processor = self.batch_processor

    async def start(self):
        print(START_BANNER)
        logger.info("Initializing Telegram Replace Editor Bot...")

        # Connect MongoDB
        await self.db.connect()

        # Register handlers
        register_command_handlers(self.app)
        register_batch_workflow_handlers(self.app)

        # Start Health Server
        self.health_runner = await start_health_server(config.HOST, config.PORT)

        # Start Pyrogram Bot
        await self.app.start()
        bot_info = await self.app.get_me()
        logger.info(f"Bot started successfully as @{bot_info.username} (ID: {bot_info.id})")

    async def stop(self):
        logger.info("Initiating graceful shutdown...")

        if self.app and self.app.is_connected:
            await self.app.stop()
            logger.info("Telegram Bot Client stopped.")

        if self.health_runner:
            await self.health_runner.cleanup()
            logger.info("Health check server stopped.")

        if self.db:
            await self.db.close()
            logger.info("MongoDB connection closed.")

        logger.info("Shutdown completed.")

async def main():
    bot = TelegramReplaceBot()

    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    def signal_handler():
        logger.info("Received shutdown signal.")
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, signal_handler)
        except NotImplementedError:
            pass

    try:
        await bot.start()
        await stop_event.wait()
    except Exception as e:
        logger.critical(f"Fatal error during runtime: {e}", exc_info=True)
    finally:
        await bot.stop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
