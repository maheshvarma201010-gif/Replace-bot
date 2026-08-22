import aiohttp
import time
from typing import Optional, Dict, Any
from database.mongodb import Database
from utils.logger import logger

POKEAPI_BASE_URL = "https://pokeapi.co/api/v2/"

class PokeAPIService:
    def __init__(self, db: Database):
        self.db = db
        self.session: Optional[aiohttp.ClientSession] = None

    async def get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session

    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()

    async def get_pokemon_data(self, pokemon_id_or_name: str) -> Optional[Dict[str, Any]]:
        lookup_key = str(pokemon_id_or_name).lower().strip()

        # Check cache
        cached = await self.db.pokemon_cache.find_one({
            "$or": [{"pokemon_id": int(lookup_key) if lookup_key.isdigit() else None}, {"name": lookup_key}]
        })
        if cached:
            return cached

        # Fetch from PokéAPI
        session = await self.get_session()
        url = f"{POKEAPI_BASE_URL}pokemon/{lookup_key}"
        try:
            async with session.get(url) as resp:
                if resp.status != 200:
                    logger.warning(f"PokéAPI status {resp.status} for {lookup_key}")
                    return None
                data = await resp.json()
        except Exception as e:
            logger.error(f"Error requesting PokéAPI for {lookup_key}: {e}")
            return None

        # Extract required fields
        p_id = data["id"]
        name = data["name"].capitalize()

        # Artwork
        artwork = (
            data.get("sprites", {})
            .get("other", {})
            .get("official-artwork", {})
            .get("front_default")
        )
        if not artwork:
            artwork = data.get("sprites", {}).get("front_default", "")

        shiny_artwork = (
            data.get("sprites", {})
            .get("other", {})
            .get("official-artwork", {})
            .get("front_shiny")
        )
        if not shiny_artwork:
            shiny_artwork = data.get("sprites", {}).get("front_shiny", artwork)

        # Stats
        stats_dict = {}
        for s in data.get("stats", []):
            stat_name = s["stat"]["name"].replace("-", "_")
            stats_dict[stat_name] = s["base_stat"]

        # Types
        types = [t["type"]["name"] for t in data.get("types", [])]

        # Abilities
        abilities = [a["ability"]["name"] for a in data.get("abilities", [])]

        # Moves (extract up to 10 move names)
        moves = [m["move"]["name"] for m in data.get("moves", [])[:10]]

        # Species / Evolution chain URL
        species_url = data.get("species", {}).get("url", "")

        cache_doc = {
            "pokemon_id": p_id,
            "name": name.lower(),
            "display_name": name,
            "artwork": artwork,
            "shiny_artwork": shiny_artwork,
            "base_stats": {
                "hp": stats_dict.get("hp", 45),
                "attack": stats_dict.get("attack", 49),
                "defense": stats_dict.get("defense", 49),
                "special_attack": stats_dict.get("special_attack", 65),
                "special_defense": stats_dict.get("special_defense", 65),
                "speed": stats_dict.get("speed", 45)
            },
            "types": types,
            "abilities": abilities,
            "moves": moves,
            "species_url": species_url,
            "cached_at": time.time()
        }

        await self.db.pokemon_cache.update_one(
            {"pokemon_id": p_id},
            {"$set": cache_doc},
            upsert=True
        )

        return cache_doc

    async def get_move_details(self, move_name: str) -> Dict[str, Any]:
        move_key = move_name.lower().replace(" ", "-")

        # Check cache
        cached = await self.db.db["move_cache"].find_one({"name": move_key})
        if cached:
            return cached

        session = await self.get_session()
        url = f"{POKEAPI_BASE_URL}move/{move_key}"
        try:
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    move_doc = {
                        "name": move_key,
                        "power": data.get("power") or 40,
                        "accuracy": data.get("accuracy") or 100,
                        "type": data.get("type", {}).get("name", "normal"),
                        "damage_class": data.get("damage_class", {}).get("name", "physical")
                    }
                    await self.db.db["move_cache"].update_one(
                        {"name": move_key},
                        {"$set": move_doc},
                        upsert=True
                    )
                    return move_doc
        except Exception as e:
            logger.error(f"Error fetching move {move_key}: {e}")

        # Fallback default move stats
        return {
            "name": move_key,
            "power": 40,
            "accuracy": 100,
            "type": "normal",
            "damage_class": "physical"
        }

    async def get_evolution_chain(self, species_url: str) -> Optional[Dict[str, Any]]:
        if not species_url:
            return None

        session = await self.get_session()
        try:
            async with session.get(species_url) as resp:
                if resp.status != 200:
                    return None
                species_data = await resp.json()
                evo_chain_url = species_data.get("evolution_chain", {}).get("url")
                if not evo_chain_url:
                    return None

            async with session.get(evo_chain_url) as resp:
                if resp.status != 200:
                    return None
                return await resp.json()
        except Exception as e:
            logger.error(f"Error fetching evolution chain: {e}")
            return None
