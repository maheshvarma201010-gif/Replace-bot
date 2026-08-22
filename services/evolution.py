from typing import Optional, Dict, Any, List
from services.pokeapi import PokeAPIService
from utils.logger import logger

class EvolutionService:
    def __init__(self, pokeapi_service: PokeAPIService):
        self.pokeapi = pokeapi_service

    async def check_evolution(self, pokemon_id: int, level: int, item_used: Optional[str] = None) -> Optional[Dict[str, Any]]:
        pokemon_data = await self.pokeapi.get_pokemon_data(str(pokemon_id))
        if not pokemon_data or not pokemon_data.get("species_url"):
            return None

        chain_data = await self.pokeapi.get_evolution_chain(pokemon_data["species_url"])
        if not chain_data or "chain" not in chain_data:
            return None

        evolution_target = self._parse_chain_for_target(
            chain_data["chain"],
            pokemon_data["display_name"].lower(),
            level,
            item_used
        )

        if evolution_target:
            target_data = await self.pokeapi.get_pokemon_data(evolution_target)
            return target_data

        return None

    def _parse_chain_for_target(self, chain_node: Dict[str, Any], current_name: str, level: int, item_used: Optional[str]) -> Optional[str]:
        node_name = chain_node.get("species", {}).get("name", "").lower()

        if node_name == current_name:
            for evo in chain_node.get("evolves_to", []):
                for detail in evo.get("evolution_details", []):
                    # Level condition
                    min_level = detail.get("min_level")
                    trigger = detail.get("trigger", {}).get("name")
                    item = detail.get("item", {})
                    item_name = item.get("name") if item else None

                    if trigger == "level-up":
                        if min_level and level >= min_level:
                            return evo.get("species", {}).get("name")
                        elif not min_level and not item_name:
                            # Default level up threshold if unspecified
                            if level >= 16:
                                return evo.get("species", {}).get("name")

                    if trigger == "use-item" and item_used and item_name:
                        formatted_item = item_name.replace("-", "_")
                        if formatted_item == item_used or item_name == item_used:
                            return evo.get("species", {}).get("name")

            return None

        for evo in chain_node.get("evolves_to", []):
            res = self._parse_chain_for_target(evo, current_name, level, item_used)
            if res:
                return res

        return None
