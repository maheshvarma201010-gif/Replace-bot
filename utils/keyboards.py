from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import List, Dict, Any
from utils.helpers import ITEM_NAME_MAP, ITEM_PRICES

def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🌟 Starter", callback_data="menu_starter"),
            InlineKeyboardButton("📖 Pokédex", callback_data="menu_pokedex")
        ],
        [
            InlineKeyboardButton("👤 Profile", callback_data="menu_profile"),
            InlineKeyboardButton("🎒 Inventory", callback_data="menu_inventory")
        ],
        [
            InlineKeyboardButton("⚔️ Battle", callback_data="menu_battle"),
            InlineKeyboardButton("🏪 Shop", callback_data="menu_shop")
        ],
        [
            InlineKeyboardButton("🎁 Daily", callback_data="menu_daily"),
            InlineKeyboardButton("🏆 Leaderboard", callback_data="menu_top")
        ]
    ])

def starter_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🌿 Bulbasaur", callback_data="starter_bulbasaur"),
            InlineKeyboardButton("🔥 Charmander", callback_data="starter_charmander"),
            InlineKeyboardButton("💧 Squirtle", callback_data="starter_squirtle")
        ]
    ])

def catch_keyboard(spawn_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🔴 Catch", callback_data=f"catch_{spawn_id}"),
            InlineKeyboardButton("💡 Hint", callback_data=f"hint_{spawn_id}")
        ]
    ])

def pokedex_keyboard(page: int, total_pages: int, show_shiny: bool = False) -> InlineKeyboardMarkup:
    buttons = []
    nav_buttons = []

    if page > 1:
        nav_buttons.append(InlineKeyboardButton("◀️ Previous", callback_data=f"pokedex_page_{page-1}_{1 if show_shiny else 0}"))
    if page < total_pages:
        nav_buttons.append(InlineKeyboardButton("Next ▶️", callback_data=f"pokedex_page_{page+1}_{1 if show_shiny else 0}"))

    if nav_buttons:
        buttons.append(nav_buttons)

    shiny_toggle_label = "✨ Show Shiny" if not show_shiny else "✨ Show Normal"
    toggle_val = 0 if show_shiny else 1
    buttons.append([
        InlineKeyboardButton(shiny_toggle_label, callback_data=f"pokedex_page_1_{toggle_val}"),
        InlineKeyboardButton("🏠 Menu", callback_data="menu_main")
    ])

    return InlineKeyboardMarkup(buttons)

def pokedex_list_keyboard(pokemon_list: List[Dict[str, Any]], page: int, total_pages: int) -> InlineKeyboardMarkup:
    buttons = []
    for p in pokemon_list:
        shiny_prefix = "✨ " if p.get("is_shiny") else ""
        btn_text = f"{shiny_prefix}{p['name']} (Lv. {p['level']})"
        buttons.append([InlineKeyboardButton(btn_text, callback_data=f"pok_details_{p['instance_id']}")])

    nav_buttons = []
    if page > 1:
        nav_buttons.append(InlineKeyboardButton("◀️ Prev", callback_data=f"pokedex_page_{page-1}"))
    nav_buttons.append(InlineKeyboardButton(f"📄 {page}/{total_pages}", callback_data="pokedex_ignore"))
    if page < total_pages:
        nav_buttons.append(InlineKeyboardButton("Next ▶️", callback_data=f"pokedex_page_{page+1}"))

    buttons.append(nav_buttons)
    buttons.append([InlineKeyboardButton("🏠 Menu", callback_data="menu_main")])
    return InlineKeyboardMarkup(buttons)

def shop_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    for item_key, price in ITEM_PRICES.items():
        name = ITEM_NAME_MAP.get(item_key, item_key)
        buttons.append([InlineKeyboardButton(f"{name} — {price} 💰", callback_data=f"buy_{item_key}")])
    buttons.append([InlineKeyboardButton("🏠 Menu", callback_data="menu_main")])
    return InlineKeyboardMarkup(buttons)

def inventory_keyboard(items: Dict[str, int]) -> InlineKeyboardMarkup:
    buttons = []
    for item_key, count in items.items():
        if count > 0 and "stone" in item_key or item_key == "rare_candy":
            name = ITEM_NAME_MAP.get(item_key, item_key)
            buttons.append([InlineKeyboardButton(f"Use {name} ({count})", callback_data=f"useitem_{item_key}")])
    buttons.append([InlineKeyboardButton("🏠 Menu", callback_data="menu_main")])
    return InlineKeyboardMarkup(buttons)

def battle_actions_keyboard(battle_id: str, user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("⚔️ Attack", callback_data=f"b_atk_{battle_id}_{user_id}"),
            InlineKeyboardButton("🛡 Defend", callback_data=f"b_def_{battle_id}_{user_id}")
        ],
        [
            InlineKeyboardButton("🔄 Switch", callback_data=f"b_sw_{battle_id}_{user_id}"),
            InlineKeyboardButton("🏃 Run", callback_data=f"b_run_{battle_id}_{user_id}")
        ]
    ])

def battle_moves_keyboard(battle_id: str, user_id: int, moves: List[str]) -> InlineKeyboardMarkup:
    buttons = []
    row = []
    for m in moves:
        row.append(InlineKeyboardButton(f"⚡ {m.capitalize()}", callback_data=f"b_move_{battle_id}_{user_id}_{m}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton("🔙 Back", callback_data=f"b_back_{battle_id}_{user_id}")])
    return InlineKeyboardMarkup(buttons)

def trade_request_keyboard(trade_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Accept", callback_data=f"trade_accept_{trade_id}"),
            InlineKeyboardButton("❌ Reject", callback_data=f"trade_reject_{trade_id}")
        ]
    ])

def trade_action_keyboard(trade_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🐾 Select Pokémon", callback_data=f"trade_select_{trade_id}"),
            InlineKeyboardButton("✅ Confirm", callback_data=f"trade_confirm_{trade_id}")
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data=f"trade_cancel_{trade_id}")
        ]
    ])

def evolution_keyboard(instance_id: str, target_name: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(f"✨ Evolve to {target_name}", callback_data=f"evo_confirm_{instance_id}"),
            InlineKeyboardButton("❌ Cancel", callback_data=f"evo_cancel_{instance_id}")
        ]
    ])
