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
from handlers.region import register_region_handlers
from handlers.hunt import register_hunt_handlers
from handlers.team import register_team_handlers
from handlers.panel import register_panel_handlers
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

    async def _send_startup_notifications(self):
        ready_message = "🤖 **Pokémon Bot is online and ready!** 🎮\n\nType /start to begin your adventure!"
        recipients = set()

        if config.OWNER_ID:
            recipients.add(config.OWNER_ID)
        for admin_id in config.ADMIN_IDS:
            if admin_id:
                recipients.add(admin_id)

        try:
            cursor = self.db.users.find({}, {"user_id": 1})
            async for user_doc in cursor:
                uid = user_doc.get("user_id")
                if uid:
                    recipients.add(uid)
        except Exception as e:
            logger.error(f"Error fetching users for startup notification: {e}")

        logger.info(f"Sending startup notification to {len(recipients)} recipient(s)...")
        sent_count = 0
        for chat_id in recipients:
            try:
                await self.app.send_message(chat_id, ready_message)
                sent_count += 1
            except Exception as e:
                logger.debug(f"Could not send startup message to {chat_id}: {e}")

        logger.info(f"Startup notifications sent successfully to {sent_count} recipient(s).")

    async def start(self):
        logger.info("Initializing Pokémon Telegram Game Bot...")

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
        register_region_handlers(self.app)
        register_hunt_handlers(self.app)
        register_team_handlers(self.app)
        register_panel_handlers(self.app)

        self.cleanup_task = asyncio.create_task(self._cleanup_loop())

        await self.app.start()
        bot_info = await self.app.get_me()
        logger.info(f"✨ Pokémon Bot successfully started as @{bot_info.username} (ID: {bot_info.id})")

        asyncio.create_task(self._send_startup_notifications())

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
