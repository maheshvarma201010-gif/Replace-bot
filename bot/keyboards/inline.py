from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_start_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🚀 Start Batch", callback_data="btn_batch_start")],
        [
            InlineKeyboardButton("❓ Help", callback_data="btn_help"),
            InlineKeyboardButton("👨‍💻 Developer", url="https://t.me/KidCoder")
        ]
    ])

def get_confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Start", callback_data="confirm_start_batch"),
            InlineKeyboardButton("❌ Cancel", callback_data="confirm_cancel_batch")
        ]
    ])

def get_back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Back to Main Menu", callback_data="btn_main_menu")]
    ])
