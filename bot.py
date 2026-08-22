import asyncio
import signal
import sys
from pyrogram import Client
from config import config
from database.mongodb import Database
from database.battles import BattlesDAO
from database.trades import TradesDAO
from handlers.start import register_start_handlers
from handlers.profile import register_profile_handlers
from handlers.pokedex import register_pokedex_handlers
from handlers.daily import register_daily_handlers
from handlers.shop import register_shop_handlers
from handlers.inventory import register_inventory_handlers
from handlers.catch import register_catch_handlers
from handlers.battle import register_battle_handlers
from handlers.trade import register_trade_handlers
from handlers.admin import register_admin_handlers
from utils.logger import logger

class PokemonGameBot:
    def __init__(self):
        config.validate()

        self.app = Client(
            name="pokemon_telegram_bot",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            bot_token=config.BOT_TOKEN,
            in_memory=True
        )

        self.db = Database(config.MONGO_URI, config.DATABASE_NAME)
        self.app.db = self.db
        self.cleanup_task = None

    async def _cleanup_loop(self):
        battles_dao = BattlesDAO(self.db)
        trades_dao = TradesDAO(self.db)
        while True:
            try:
                await asyncio.sleep(60)
                await battles_dao.clean_expired_battles()
                await trades_dao.clean_expired_trades()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup background task: {e}")

    async def start(self):
        logger.info("Initializing Pokémon Telegram Game Bot...")

        # Connect to MongoDB
        await self.db.connect()

        # Register Pyrogram Handlers
        register_start_handlers(self.app)
        register_profile_handlers(self.app)
        register_pokedex_handlers(self.app)
        register_daily_handlers(self.app)
        register_shop_handlers(self.app)
        register_inventory_handlers(self.app)
        register_catch_handlers(self.app)
        register_battle_handlers(self.app)
        register_trade_handlers(self.app)
        register_admin_handlers(self.app)

        # Start cleanup task
        self.cleanup_task = asyncio.create_task(self._cleanup_loop())

        # Start Pyrogram Client
        await self.app.start()
        bot_info = await self.app.get_me()
        logger.info(f"✨ Pokémon Bot successfully started as @{bot_info.username} (ID: {bot_info.id})")

    async def stop(self):
        logger.info("Initiating graceful shutdown...")

        if self.cleanup_task:
            self.cleanup_task.cancel()

        if self.app and self.app.is_connected:
            await self.app.stop()
            logger.info("Pyrogram Client stopped.")

        if self.db:
            await self.db.close()

        logger.info("Shutdown completed.")

async def main():
    bot = PokemonGameBot()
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
        logger.critical(f"Fatal runtime error: {e}", exc_info=True)
    finally:
        await bot.stop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
