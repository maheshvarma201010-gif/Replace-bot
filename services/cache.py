from typing import Optional, Dict, Any
from services.pokeapi import PokeAPIService

class CacheService:
    def __init__(self, pokeapi_service: PokeAPIService):
        self.pokeapi = pokeapi_service

    async def get_pokemon(self, pokemon_id_or_name: str) -> Optional[Dict[str, Any]]:
        return await self.pokeapi.get_pokemon_data(pokemon_id_or_name)

    async def get_move(self, move_name: str) -> Dict[str, Any]:
        return await self.pokeapi.get_move_details(move_name)
