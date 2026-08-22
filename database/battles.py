import uuid
import time
from typing import Optional, Dict, Any
from database.mongodb import Database

class BattlesDAO:
    def __init__(self, db: Database):
        self.db = db

    async def create_battle(
        self,
        player1_id: int,
        player1_name: str,
        player1_pokemon: Dict[str, Any],
        player2_id: int,
        player2_name: str,
        player2_pokemon: Dict[str, Any]
    ) -> Dict[str, Any]:
        battle_id = str(uuid.uuid4())

        battle_doc = {
            "battle_id": battle_id,
            "player1": {
                "id": player1_id,
                "name": player1_name,
                "active_pokemon": player1_pokemon,
                "hp": player1_pokemon["stats"]["hp"],
                "max_hp": player1_pokemon["stats"]["hp"],
                "defending": False
            },
            "player2": {
                "id": player2_id,
                "name": player2_name,
                "active_pokemon": player2_pokemon,
                "hp": player2_pokemon["stats"]["hp"],
                "max_hp": player2_pokemon["stats"]["hp"],
                "defending": False
            },
            "current_turn": player1_id if player1_pokemon["stats"]["speed"] >= player2_pokemon["stats"]["speed"] else player2_id,
            "status": "active", # active, finished
            "log": ["⚔️ Battle started!"],
            "created_at": time.time(),
            "updated_at": time.time()
        }

        await self.db.battles.insert_one(battle_doc)
        return battle_doc

    async def get_battle(self, battle_id: str) -> Optional[Dict[str, Any]]:
        return await self.db.battles.find_one({"battle_id": battle_id})

    async def get_active_battle_for_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        return await self.db.battles.find_one({
            "$or": [{"player1.id": user_id}, {"player2.id": user_id}],
            "status": "active"
        })

    async def update_battle(self, battle_id: str, update_fields: Dict[str, Any]) -> bool:
        update_fields["updated_at"] = time.time()
        res = await self.db.battles.update_one(
            {"battle_id": battle_id},
            {"$set": update_fields}
        )
        return res.modified_count > 0

    async def finish_battle(self, battle_id: str, winner_id: int, loser_id: int) -> bool:
        res = await self.db.battles.update_one(
            {"battle_id": battle_id},
            {
                "$set": {
                    "status": "finished",
                    "winner_id": winner_id,
                    "loser_id": loser_id,
                    "updated_at": time.time()
                }
            }
        )
        return res.modified_count > 0

    async def clean_expired_battles(self, max_age_seconds: int = 300):
        cutoff = time.time() - max_age_seconds
        await self.db.battles.update_many(
            {"status": "active", "updated_at": {"$lt": cutoff}},
            {"$set": {"status": "expired"}}
        )
