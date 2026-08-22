import random
import uuid
import time
from typing import Optional, Dict, Any
from database.mongodb import Database
from services.pokeapi import PokeAPIService
from utils.logger import logger

LEGENDARY_IDS = {
    144, 145, 146, 150, 151, # Gen 1
    243, 244, 245, 249, 250, 251, # Gen 2
    377, 378, 379, 380, 381, 382, 383, 384, 385, 386 # Gen 3
}

RARE_IDS = {
    3, 6, 9, 26, 59, 65, 68, 94, 130, 131, 139, 142, 143, # Gen 1 stage 2/3
    149, 248, 373, 376 # Psuedo legendaries
}

class SpawnService:
    def __init__(self, db: Database, pokeapi_service: PokeAPIService):
        self.db = db
        self.pokeapi = pokeapi_service

    async def get_group_settings(self, chat_id: int) -> Dict[str, Any]:
        group = await self.db.groups.find_one({"chat_id": chat_id})
        if not group:
            group = {
                "chat_id": chat_id,
                "spawn_status": True,
                "spawn_interval": 10, # messages required
                "message_count": 0,
                "rare_probability": 0.10,
                "legendary_probability": 0.02,
                "shiny_probability": 0.05
            }
            await self.db.groups.insert_one(group)
        return group

    async def update_group_settings(self, chat_id: int, settings: Dict[str, Any]):
        await self.db.groups.update_one(
            {"chat_id": chat_id},
            {"$set": settings},
            upsert=True
        )

    async def generate_random_pokemon(self, rare_prob: float = 0.10, leg_prob: float = 0.02, shiny_prob: float = 0.05) -> Dict[str, Any]:
        roll = random.random()
        if roll < leg_prob:
            pokemon_id = random.choice(list(LEGENDARY_IDS))
            rarity = "Legendary"
        elif roll < (leg_prob + rare_prob):
            pokemon_id = random.choice(list(RARE_IDS))
            rarity = "Rare"
        else:
            # Common Pokémon ID from 1 to 151 excluding legendaries and rares
            all_ids = set(range(1, 152)) - LEGENDARY_IDS - RARE_IDS
            pokemon_id = random.choice(list(all_ids))
            rarity = "Normal"

        is_shiny = random.random() < shiny_prob

        data = await self.pokeapi.get_pokemon_data(str(pokemon_id))
        if not data:
            # Fallback to Pikachu
            data = await self.pokeapi.get_pokemon_data("25")
            pokemon_id = 25

        return {
            "pokemon_id": pokemon_id,
            "name": data["display_name"],
            "rarity": rarity,
            "is_shiny": is_shiny,
            "artwork": data["shiny_artwork"] if is_shiny else data["artwork"],
            "base_stats": data["base_stats"],
            "types": data["types"],
            "moves": data["moves"]
        }

    async def spawn_in_chat(self, chat_id: int, rare_prob: float = 0.10, leg_prob: float = 0.02, shiny_prob: float = 0.05) -> Optional[Dict[str, Any]]:
        poke_info = await self.generate_random_pokemon(rare_prob, leg_prob, shiny_prob)
        spawn_id = str(uuid.uuid4())

        spawn_doc = {
            "spawn_id": spawn_id,
            "chat_id": chat_id,
            "pokemon_id": poke_info["pokemon_id"],
            "name": poke_info["name"],
            "rarity": poke_info["rarity"],
            "is_shiny": poke_info["is_shiny"],
            "artwork": poke_info["artwork"],
            "base_stats": poke_info["base_stats"],
            "types": poke_info["types"],
            "moves": poke_info["moves"],
            "active": True,
            "caught_by": None,
            "created_at": time.time()
        }

        # Overwrite previous active spawn in chat
        await self.db.spawns.update_one(
            {"chat_id": chat_id},
            {"$set": spawn_doc},
            upsert=True
        )

        return spawn_doc

    async def claim_spawn(self, spawn_id: str, user_id: int) -> Dict[str, Any]:
        """
        Atomic update to claim spawn and prevent race conditions.
        Returns result dict.
        """
        result = await self.db.spawns.find_one_and_update(
            {"spawn_id": spawn_id, "active": True},
            {"$set": {"active": False, "caught_by": user_id, "caught_at": time.time()}},
            return_document=False
        )

        if not result:
            return {"success": False, "reason": "already_caught_or_expired"}

        return {"success": True, "spawn": result}
