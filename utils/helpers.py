from typing import Dict, List, Any

TYPE_EMOJIS = {
    "normal": "⚪ Normal",
    "fire": "🔥 Fire",
    "water": "💧 Water",
    "grass": "🌿 Grass",
    "electric": "⚡ Electric",
    "ice": "❄️ Ice",
    "fighting": "🥊 Fighting",
    "poison": "☠️ Poison",
    "ground": "🏜️ Ground",
    "flying": "🕊️ Flying",
    "psychic": "🔮 Psychic",
    "bug": "🐛 Bug",
    "rock": "🪨 Rock",
    "ghost": "👻 Ghost",
    "dragon": "🐉 Dragon",
    "steel": "🔩 Steel",
    "dark": "🌙 Dark",
    "fairy": "✨ Fairy"
}

ITEM_NAME_MAP = {
    "poke_ball": "🔴 Poké Ball",
    "great_ball": "🔵 Great Ball",
    "ultra_ball": "🟣 Ultra Ball",
    "potion": "❤️ Potion",
    "super_potion": "💊 Super Potion",
    "rare_candy": "🍬 Rare Candy",
    "fire_stone": "🔥 Fire Stone",
    "water_stone": "💧 Water Stone",
    "leaf_stone": "🌿 Leaf Stone",
    "thunder_stone": "⚡ Thunder Stone"
}

ITEM_PRICES = {
    "poke_ball": 100,
    "great_ball": 300,
    "ultra_ball": 700,
    "potion": 150,
    "super_potion": 400,
    "rare_candy": 1000,
    "fire_stone": 1500,
    "water_stone": 1500,
    "leaf_stone": 1500,
    "thunder_stone": 1500
}

def format_types(types: List[str]) -> str:
    return ", ".join([TYPE_EMOJIS.get(t.lower(), t.capitalize()) for t in types])

def get_stat_summary(stats: Dict[str, int]) -> str:
    return (
        f"❤️ HP: {stats.get('hp', 0)}\n"
        f"⚔️ Attack: {stats.get('attack', 0)}\n"
        f"🛡 Defense: {stats.get('defense', 0)}\n"
        f"💥 Sp. Atk: {stats.get('special_attack', 0)}\n"
        f"🛡️ Sp. Def: {stats.get('special_defense', 0)}\n"
        f"⚡ Speed: {stats.get('speed', 0)}"
    )

def get_iv_summary(ivs: Dict[str, int]) -> str:
    total_iv = sum(ivs.values())
    percentage = round((total_iv / 186) * 100, 1)
    return (
        f"HP: {ivs.get('hp', 0)}/31 | Atk: {ivs.get('attack', 0)}/31 | Def: {ivs.get('defense', 0)}/31\n"
        f"Sp.Atk: {ivs.get('special_attack', 0)}/31 | Sp.Def: {ivs.get('special_defense', 0)}/31 | Spd: {ivs.get('speed', 0)}/31\n"
        f"📊 Total IV: {percentage}%"
    )
