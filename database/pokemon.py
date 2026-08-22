import uuid
import random
import time
from typing import Optional, List, Dict, Any
from database.mongodb import Database

class PokemonDAO:
    def __init__(self, db: Database):
        self.db = db

    async def create_pokemon_instance(
        self,
        owner_id: int,
        pokemon_id: int,
        name: str,
        base_stats: Dict[str, int],
        types: List[str],
        moves: List[str],
        is_shiny: bool = False,
        level: int = 5
    ) -> Dict[str, Any]:
        instance_id = str(uuid.uuid4())

        # Random IVs between 0 and 31
        ivs = {
            "hp": random.randint(0, 31),
            "attack": random.randint(0, 31),
            "defense": random.randint(0, 31),
            "special_attack": random.randint(0, 31),
            "special_defense": random.randint(0, 31),
            "speed": random.randint(0, 31)
        }

        # Calculate stats with base_stats and IVs at given level
        stats = self.calculate_stats(base_stats, ivs, level)

        doc = {
            "instance_id": instance_id,
            "pokemon_id": pokemon_id,
            "name": name,
            "owner_id": owner_id,
            "level": level,
            "xp": 0,
            "base_stats": base_stats,
            "ivs": ivs,
            "stats": stats,
            "current_hp": stats["hp"],
            "is_shiny": is_shiny,
            "types": types,
            "moves": moves,
            "caught_at": time.time()
        }

        await self.db.pokemon_instances.insert_one(doc)
        return doc

    @staticmethod
    def calculate_stats(base_stats: Dict[str, int], ivs: Dict[str, int], level: int) -> Dict[str, int]:
        stats = {}
        for stat_name in ["hp", "attack", "defense", "special_attack", "special_defense", "speed"]:
            base = base_stats.get(stat_name, 50)
            iv = ivs.get(stat_name, 10)
            if stat_name == "hp":
                stats["hp"] = int(((2 * base + iv) * level) / 100) + level + 10
            else:
                stats[stat_name] = int(((2 * base + iv) * level) / 100) + 5
        return stats

    async def get_instance(self, instance_id: str) -> Optional[Dict[str, Any]]:
        return await self.db.pokemon_instances.find_one({"instance_id": instance_id})

    async def get_user_pokemon(self, owner_id: int, limit: int = 10, skip: int = 0) -> List[Dict[str, Any]]:
        cursor = self.db.pokemon_instances.find({"owner_id": owner_id}).sort("caught_at", -1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def count_user_pokemon(self, owner_id: int) -> int:
        return await self.db.pokemon_instances.count_documents({"owner_id": owner_id})

    async def add_xp(self, instance_id: str, xp_amount: int) -> Dict[str, Any]:
        pokemon = await self.get_instance(instance_id)
        if not pokemon:
            return {"leveled_up": False}

        current_xp = pokemon.get("xp", 0) + xp_amount
        current_level = pokemon.get("level", 1)
        base_stats = pokemon.get("base_stats", {})
        ivs = pokemon.get("ivs", {})

        new_level = current_level
        while current_xp >= new_level * 50:
            new_level += 1

        leveled_up = new_level > current_level
        new_stats = pokemon["stats"]
        if leveled_up:
            new_stats = self.calculate_stats(base_stats, ivs, new_level)

        await self.db.pokemon_instances.update_one(
            {"instance_id": instance_id},
            {
                "$set": {
                    "xp": current_xp,
                    "level": new_level,
                    "stats": new_stats,
                    "current_hp": new_stats["hp"]
                }
            }
        )

        return {
            "leveled_up": leveled_up,
            "old_level": current_level,
            "new_level": new_level,
            "name": pokemon["name"]
        }

    async def update_owner(self, instance_id: str, new_owner_id: int) -> bool:
        res = await self.db.pokemon_instances.update_one(
            {"instance_id": instance_id},
            {"$set": {"owner_id": new_owner_id}}
        )
        return res.modified_count > 0

    async def evolve_pokemon(self, instance_id: str, new_pokemon_id: int, new_name: str, new_base_stats: Dict[str, int], new_types: List[str], new_moves: List[str]):
        pokemon = await self.get_instance(instance_id)
        if not pokemon:
            return False

        ivs = pokemon.get("ivs", {})
        level = pokemon.get("level", 1)
        new_stats = self.calculate_stats(new_base_stats, ivs, level)

        await self.db.pokemon_instances.update_one(
            {"instance_id": instance_id},
            {
                "$set": {
                    "pokemon_id": new_pokemon_id,
                    "name": new_name,
                    "base_stats": new_base_stats,
                    "stats": new_stats,
                    "current_hp": new_stats["hp"],
                    "types": new_types,
                    "moves": new_moves
                }
            }
        )
        return True
