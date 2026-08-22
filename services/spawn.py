import random
import uuid
import time
from typing import Optional, Dict, Any, List
from database.mongodb import Database
from services.pokeapi import PokeAPIService
from utils.logger import logger

# Region ID Ranges
REGIONS = {
    "Kanto": (1, 151),
    "Johto": (152, 251),
    "Hoenn": (252, 386),
    "Sinnoh": (387, 493),
    "Unova": (494, 649),
    "Kalos": (650, 721),
    "Alola": (722, 809),
    "Galar": (810, 905),
    "Paldea": (906, 1025)
}

LEGENDARY_IDS = {
    144, 145, 146, 150, 151, # Kanto
    243, 244, 245, 249, 250, 251, # Johto
    377, 378, 379, 380, 381, 382, 383, 384, 385, 386, # Hoenn
    480, 481, 482, 483, 484, 485, 486, 487, 488, 490, 491, 492, 493, # Sinnoh
    638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, # Unova
    716, 717, 718, 719, 720, 721, # Kalos
    785, 786, 787, 788, 789, 790, 791, 792, 800, # Alola
    888, 889, 890, 891, 892, 893, 898, # Galar
    1001, 1002, 1003, 1004, 1007, 1008, 1014, 1015, 1016, 1017, 1024, 1025 # Paldea
}

RARE_IDS = {
    3, 6, 9, 26, 59, 65, 68, 94, 130, 131, 139, 142, 143, 149, # Kanto
    154, 157, 160, 212, 214, 229, 248, # Johto
    254, 257, 260, 282, 306, 330, 350, 373, 376, # Hoenn
    389, 392, 395, 445, 448, 466, 467, # Sinnoh
    497, 500, 503, 571, 609, 635, # Unova
    652, 655, 658, 706, 715, # Kalos
    724, 727, 730, 784, # Alola
    812, 815, 818, 887, # Galar
    908, 911, 914, 998 # Paldea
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
                "spawn_interval": 10,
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

    async def generate_random_pokemon(
        self,
        region: str = "Kanto",
        safari_mode: bool = False,
        rare_prob: float = 0.10,
        leg_prob: float = 0.02,
        shiny_prob: float = 0.05
    ) -> Dict[str, Any]:
        region_min, region_max = REGIONS.get(region, (1, 151))
        region_range = set(range(region_min, region_max + 1))

        if safari_mode:
            # Safari mode only spawns Rare or Legendary Pokémon from region
            safari_pool = (LEGENDARY_IDS | RARE_IDS) & region_range
            if not safari_pool:
                safari_pool = region_range
            pokemon_id = random.choice(list(safari_pool))
            rarity = "Legendary" if pokemon_id in LEGENDARY_IDS else "Rare"
        else:
            roll = random.random()
            leg_pool = LEGENDARY_IDS & region_range
            rare_pool = RARE_IDS & region_range
            common_pool = region_range - LEGENDARY_IDS - RARE_IDS

            if roll < leg_prob and leg_pool:
                pokemon_id = random.choice(list(leg_pool))
                rarity = "Legendary"
            elif roll < (leg_prob + rare_prob) and rare_pool:
                pokemon_id = random.choice(list(rare_pool))
                rarity = "Rare"
            elif common_pool:
                pokemon_id = random.choice(list(common_pool))
                rarity = "Normal"
            else:
                pokemon_id = random.choice(list(region_range))
                rarity = "Normal"

        is_shiny = random.random() < shiny_prob

        data = await self.pokeapi.get_pokemon_data(str(pokemon_id))
        if not data:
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

    async def spawn_in_chat(
        self,
        chat_id: int,
        region: str = "Kanto",
        safari_mode: bool = False,
        rare_prob: float = 0.10,
        leg_prob: float = 0.02,
        shiny_prob: float = 0.05
    ) -> Optional[Dict[str, Any]]:
        poke_info = await self.generate_random_pokemon(region, safari_mode, rare_prob, leg_prob, shiny_prob)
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

        await self.db.spawns.update_one(
            {"chat_id": chat_id},
            {"$set": spawn_doc},
            upsert=True
        )

        return spawn_doc

    async def claim_spawn(self, spawn_id: str, user_id: int) -> Dict[str, Any]:
        result = await self.db.spawns.find_one_and_update(
            {"spawn_id": spawn_id, "active": True},
            {"$set": {"active": False, "caught_by": user_id, "caught_at": time.time()}},
            return_document=False
        )

        if not result:
            return {"success": False, "reason": "already_caught_or_expired"}

        return {"success": True, "spawn": result}
