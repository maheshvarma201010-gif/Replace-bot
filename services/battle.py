import random
from typing import Dict, Any, List
from services.pokeapi import PokeAPIService

TYPE_CHART = {
    "normal": {"rock": 0.5, "ghost": 0.0, "steel": 0.5},
    "fire": {"fire": 0.5, "water": 0.5, "grass": 2.0, "ice": 2.0, "bug": 2.0, "rock": 0.5, "dragon": 0.5, "steel": 2.0},
    "water": {"fire": 2.0, "water": 0.5, "grass": 0.5, "ground": 2.0, "rock": 2.0, "dragon": 0.5},
    "grass": {"fire": 0.5, "water": 2.0, "grass": 0.5, "poison": 0.5, "ground": 2.0, "flying": 0.5, "bug": 0.5, "rock": 2.0, "dragon": 0.5, "steel": 0.5},
    "electric": {"water": 2.0, "grass": 0.5, "electric": 0.5, "ground": 0.0, "flying": 2.0, "dragon": 0.5},
    "ice": {"fire": 0.5, "water": 0.5, "grass": 2.0, "ice": 0.5, "ground": 2.0, "flying": 2.0, "dragon": 2.0, "steel": 0.5},
    "fighting": {"normal": 2.0, "ice": 2.0, "poison": 0.5, "flying": 0.5, "psychic": 0.5, "bug": 0.5, "rock": 2.0, "ghost": 0.0, "dark": 2.0, "steel": 2.0, "fairy": 0.5},
    "poison": {"grass": 2.0, "poison": 0.5, "ground": 0.5, "rock": 0.5, "ghost": 0.5, "steel": 0.0, "fairy": 2.0},
    "ground": {"fire": 2.0, "electric": 2.0, "grass": 0.5, "poison": 2.0, "flying": 0.0, "bug": 0.5, "rock": 2.0, "steel": 2.0},
    "flying": {"electric": 0.5, "grass": 2.0, "fighting": 2.0, "bug": 2.0, "rock": 0.5, "steel": 0.5},
    "psychic": {"fighting": 2.0, "poison": 2.0, "psychic": 0.5, "dark": 0.0, "steel": 0.5},
    "bug": {"fire": 0.5, "grass": 2.0, "fighting": 0.5, "poison": 0.5, "flying": 0.5, "psychic": 2.0, "ghost": 0.5, "dark": 2.0, "steel": 0.5, "fairy": 0.5},
    "rock": {"fire": 2.0, "ice": 2.0, "fighting": 0.5, "ground": 0.5, "flying": 2.0, "bug": 2.0, "steel": 0.5},
    "ghost": {"normal": 0.0, "psychic": 2.0, "ghost": 2.0, "dark": 0.5},
    "dragon": {"dragon": 2.0, "steel": 0.5, "fairy": 0.0},
    "steel": {"fire": 0.5, "water": 0.5, "electric": 0.5, "ice": 2.0, "rock": 2.0, "steel": 0.5, "fairy": 2.0},
    "dark": {"fighting": 0.5, "psychic": 2.0, "ghost": 2.0, "dark": 0.5, "fairy": 0.5},
    "fairy": {"fire": 0.5, "fighting": 2.0, "poison": 0.5, "dragon": 2.0, "dark": 2.0, "steel": 0.5}
}

class BattleEngine:
    def __init__(self, pokeapi_service: PokeAPIService):
        self.pokeapi = pokeapi_service

    def get_type_effectiveness(self, move_type: str, defender_types: List[str]) -> float:
        effectiveness = 1.0
        m_type = move_type.lower()
        for d_type in defender_types:
            d_t = d_type.lower()
            if m_type in TYPE_CHART and d_t in TYPE_CHART[m_type]:
                effectiveness *= TYPE_CHART[m_type][d_t]
        return effectiveness

    async def calculate_damage(
        self,
        attacker: Dict[str, Any],
        defender: Dict[str, Any],
        move_name: str,
        is_defender_defending: bool = False
    ) -> Dict[str, Any]:
        move_data = await self.pokeapi.get_move_details(move_name)
        power = move_data.get("power", 40)
        move_type = move_data.get("type", "normal")
        damage_class = move_data.get("damage_class", "physical")

        # Level
        level = attacker.get("level", 5)

        # Attack & Defense stats
        stats_atk = attacker["stats"]
        stats_def = defender["stats"]

        if damage_class == "special":
            atk_stat = stats_atk.get("special_attack", 50)
            def_stat = stats_def.get("special_defense", 50)
        else:
            atk_stat = stats_atk.get("attack", 50)
            def_stat = stats_def.get("defense", 50)

        # STAB (Same Type Attack Bonus)
        attacker_types = [t.lower() for t in attacker.get("types", [])]
        stab = 1.5 if move_type.lower() in attacker_types else 1.0

        # Type Effectiveness
        defender_types = defender.get("types", [])
        effectiveness = self.get_type_effectiveness(move_type, defender_types)

        # Critical Hit (6.25% chance)
        is_crit = random.random() < 0.0625
        crit = 1.5 if is_crit else 1.0

        # Random multiplier [0.85, 1.0]
        random_mult = random.uniform(0.85, 1.0)

        # Base Formula
        base_damage = (((2 * level / 5 + 2) * power * (atk_stat / max(def_stat, 1))) / 50 + 2)
        total_damage = int(base_damage * stab * effectiveness * crit * random_mult)

        if is_defender_defending:
            total_damage = int(total_damage * 0.5)

        total_damage = max(1, total_damage)

        return {
            "damage": total_damage,
            "is_crit": is_crit,
            "effectiveness": effectiveness,
            "move_name": move_name,
            "move_type": move_type
        }
