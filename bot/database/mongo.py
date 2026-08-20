import logging
from typing import Any, Dict, List, Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, IndexModel
from pymongo.errors import PyMongoError

logger = logging.getLogger("bot.database")

class Database:
    def __init__(self, uri: str, db_name: str):
        self.uri = uri
        self.db_name = db_name
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None

    async def connect(self):
        """Connect to MongoDB and setup indexes."""
        try:
            self.client = AsyncIOMotorClient(self.uri, serverSelectionTimeoutMS=5000)
            self.db = self.client[self.db_name]
            # Ping database to confirm connection
            await self.client.admin.command('ping')
            logger.info("Connected to MongoDB successfully.")
            await self._create_indexes()
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise e

    async def close(self):
        """Close MongoDB connection gracefully."""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed.")

    async def _create_indexes(self):
        """Create database indexes for optimal queries."""
        try:
            await self.db.admins.create_index([("user_id", ASCENDING)], unique=True)
            await self.db.resume_state.create_index([("user_id", ASCENDING)], unique=True)
            await self.db.settings.create_index([("key", ASCENDING)], unique=True)
            await self.db.batch_history.create_index([("created_at", ASCENDING)])
            logger.info("Database indexes created successfully.")
        except Exception as e:
            logger.warning(f"Error creating MongoDB indexes: {e}")

    # Admin operations
    async def add_admin(self, user_id: int, added_by: int = 0) -> bool:
        try:
            await self.db.admins.update_one(
                {"user_id": user_id},
                {"$set": {"user_id": user_id, "added_by": added_by}},
                upsert=True
            )
            return True
        except PyMongoError as e:
            logger.error(f"Error adding admin {user_id}: {e}")
            return False

    async def remove_admin(self, user_id: int) -> bool:
        try:
            result = await self.db.admins.delete_one({"user_id": user_id})
            return result.deleted_count > 0
        except PyMongoError as e:
            logger.error(f"Error removing admin {user_id}: {e}")
            return False

    async def get_admins(self) -> List[int]:
        try:
            cursor = self.db.admins.find({}, {"user_id": 1})
            admins = await cursor.to_list(length=1000)
            return [a["user_id"] for a in admins]
        except PyMongoError as e:
            logger.error(f"Error fetching admins: {e}")
            return []

    # Resume State Operations
    async def save_resume_state(self, user_id: int, state: Dict[str, Any]) -> bool:
        try:
            await self.db.resume_state.update_one(
                {"user_id": user_id},
                {"$set": state},
                upsert=True
            )
            return True
        except PyMongoError as e:
            logger.error(f"Error saving resume state for user {user_id}: {e}")
            return False

    async def get_resume_state(self, user_id: int) -> Optional[Dict[str, Any]]:
        try:
            return await self.db.resume_state.find_one({"user_id": user_id})
        except PyMongoError as e:
            logger.error(f"Error getting resume state for user {user_id}: {e}")
            return None

    async def delete_resume_state(self, user_id: int) -> bool:
        try:
            result = await self.db.resume_state.delete_one({"user_id": user_id})
            return result.deleted_count > 0
        except PyMongoError as e:
            logger.error(f"Error deleting resume state for user {user_id}: {e}")
            return False

    # Batch History Operations
    async def record_batch_history(self, record: Dict[str, Any]) -> bool:
        try:
            await self.db.batch_history.insert_one(record)
            return True
        except PyMongoError as e:
            logger.error(f"Error recording batch history: {e}")
            return False

    async def get_batch_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        try:
            cursor = self.db.batch_history.find().sort("created_at", -1).limit(limit)
            return await cursor.to_list(length=limit)
        except PyMongoError as e:
            logger.error(f"Error getting batch history: {e}")
            return []
