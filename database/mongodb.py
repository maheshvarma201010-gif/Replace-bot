from motor.motor_asyncio import AsyncIOMotorClient
from utils.logger import logger

class Database:
    def __init__(self, uri: str, db_name: str):
        self.client = AsyncIOMotorClient(uri)
        self.db = self.client[db_name]

        # Collections
        self.users = self.db["users"]
        self.pokemon_instances = self.db["pokemon_instances"]
        self.pokemon_cache = self.db["pokemon_cache"]
        self.inventory = self.db["inventory"]
        self.battles = self.db["battles"]
        self.trades = self.db["trades"]
        self.spawns = self.db["spawns"]
        self.groups = self.db["groups"]
        self.auth_groups = self.db["auth_groups"]
        self.admins = self.db["admins"]

    async def connect(self):
        try:
            await self.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB!")
            await self._create_indexes()
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise e

    async def _create_indexes(self):
        logger.info("Creating MongoDB indexes...")
        await self.users.create_index("user_id", unique=True)
        await self.users.create_index("coins")
        await self.users.create_index("level")
        await self.users.create_index("xp")

        await self.pokemon_instances.create_index("instance_id", unique=True)
        await self.pokemon_instances.create_index("owner_id")

        await self.pokemon_cache.create_index("pokemon_id", unique=True)
        await self.pokemon_cache.create_index("name")

        await self.inventory.create_index("user_id", unique=True)

        await self.battles.create_index("battle_id", unique=True)
        await self.battles.create_index("player1_id")
        await self.battles.create_index("player2_id")

        await self.trades.create_index("trade_id", unique=True)
        await self.trades.create_index("sender_id")
        await self.trades.create_index("receiver_id")

        await self.spawns.create_index("chat_id", unique=True)
        await self.spawns.create_index("spawn_id", unique=True)

        await self.groups.create_index("chat_id", unique=True)
        await self.auth_groups.create_index("chat_id", unique=True)
        await self.admins.create_index("user_id", unique=True)
        logger.info("Indexes created successfully.")

    async def close(self):
        self.client.close()
        logger.info("MongoDB connection closed.")
