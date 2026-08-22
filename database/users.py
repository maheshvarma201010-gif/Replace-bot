import time
from typing import Optional, Dict, Any, List
from database.mongodb import Database

class UsersDAO:
    def __init__(self, db: Database):
        self.db = db

    async def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        return await self.db.users.find_one({"user_id": user_id})

    async def create_user(self, user_id: int, username: str, name: str) -> Dict[str, Any]:
        existing = await self.get_user(user_id)
        if existing:
            await self.db.users.update_one(
                {"user_id": user_id},
                {"$set": {"username": username, "name": name}}
            )
            return existing

        user_doc = {
            "user_id": user_id,
            "username": username,
            "name": name,
            "coins": 500,
            "xp": 0,
            "level": 1,
            "has_starter": False,
            "selected_region": "Kanto",
            "team": [], # List of instance_ids, max 6
            "wins": 0,
            "losses": 0,
            "daily_reward_time": 0,
            "created_at": time.time()
        }
        await self.db.users.insert_one(user_doc)

        await self.db.inventory.update_one(
            {"user_id": user_id},
            {"$setOnInsert": {
                "user_id": user_id,
                "items": {
                    "poke_ball": 10,
                    "great_ball": 0,
                    "ultra_ball": 0,
                    "potion": 5,
                    "super_potion": 0,
                    "rare_candy": 0,
                    "fire_stone": 0,
                    "water_stone": 0,
                    "leaf_stone": 0,
                    "thunder_stone": 0
                }
            }},
            upsert=True
        )
        return user_doc

    async def set_selected_region(self, user_id: int, region: str):
        await self.db.users.update_one(
            {"user_id": user_id},
            {"$set": {"selected_region": region}}
        )

    async def set_user_team(self, user_id: int, team_instance_ids: List[str]):
        # Limit max 6
        team_instance_ids = team_instance_ids[:6]
        await self.db.users.update_one(
            {"user_id": user_id},
            {"$set": {"team": team_instance_ids}}
        )

    async def update_coins(self, user_id: int, amount: int) -> bool:
        res = await self.db.users.update_one(
            {"user_id": user_id},
            {"$inc": {"coins": amount}}
        )
        return res.modified_count > 0

    async def add_xp(self, user_id: int, xp_amount: int) -> Dict[str, Any]:
        user = await self.get_user(user_id)
        if not user:
            return {"leveled_up": False, "new_level": 1}

        new_xp = user.get("xp", 0) + xp_amount
        current_level = user.get("level", 1)

        new_level = current_level
        while new_xp >= new_level * 100:
            new_level += 1

        leveled_up = new_level > current_level

        await self.db.users.update_one(
            {"user_id": user_id},
            {"$set": {"xp": new_xp, "level": new_level}}
        )

        return {
            "leveled_up": leveled_up,
            "old_level": current_level,
            "new_level": new_level,
            "total_xp": new_xp
        }

    async def update_stats(self, user_id: int, won: bool):
        field = "wins" if won else "losses"
        await self.db.users.update_one(
            {"user_id": user_id},
            {"$inc": {field: 1}}
        )

    async def set_starter_chosen(self, user_id: int):
        await self.db.users.update_one(
            {"user_id": user_id},
            {"$set": {"has_starter": True}}
        )

    async def get_top_users(self, sort_by: str = "level", limit: int = 10, skip: int = 0):
        valid_fields = ["level", "xp", "coins", "wins"]
        if sort_by not in valid_fields:
            sort_by = "level"

        cursor = self.db.users.find().sort(sort_by, -1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def count_users(self) -> int:
        return await self.db.users.count_documents({})
