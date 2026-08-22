import pytest
import pytest_asyncio
from database.pokemon import PokemonDAO
from services.pokeapi import PokeAPIService
from services.battle import BattleEngine
from services.evolution import EvolutionService

def test_pokemon_stat_calculation():
    base_stats = {"hp": 45, "attack": 49, "defense": 49, "special_attack": 65, "special_defense": 65, "speed": 45}
    ivs = {"hp": 31, "attack": 31, "defense": 31, "special_attack": 31, "special_defense": 31, "speed": 31}
    level = 5

    stats = PokemonDAO.calculate_stats(base_stats, ivs, level)
    assert stats["hp"] > 0
    assert stats["attack"] > 0
    assert stats["defense"] > 0

def test_battle_type_effectiveness():
    engine = BattleEngine(pokeapi_service=None)
    # Fire vs Grass = 2.0
    eff = engine.get_type_effectiveness("fire", ["grass"])
    assert eff == 2.0

    # Water vs Fire = 2.0
    eff_water = engine.get_type_effectiveness("water", ["fire"])
    assert eff_water == 2.0

    # Normal vs Ghost = 0.0
    eff_ghost = engine.get_type_effectiveness("normal", ["ghost"])
    assert eff_ghost == 0.0

@pytest.mark.asyncio
async def test_evolution_parsing():
    evo_service = EvolutionService(pokeapi_service=None)
    fake_node = {
        "species": {"name": "bulbasaur"},
        "evolves_to": [
            {
                "species": {"name": "ivysaur"},
                "evolution_details": [
                    {"trigger": {"name": "level-up"}, "min_level": 16}
                ]
            }
        ]
    }

    # Level 10 -> Should not evolve
    res_low = evo_service._parse_chain_for_target(fake_node, "bulbasaur", level=10, item_used=None)
    assert res_low is None

    # Level 16 -> Should evolve to ivysaur
    res_high = evo_service._parse_chain_for_target(fake_node, "bulbasaur", level=16, item_used=None)
    assert res_high == "ivysaur"
