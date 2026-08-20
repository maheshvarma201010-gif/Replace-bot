import re
from typing import Optional, Tuple

START_BANNER = r"""
  ██████╗ ███████╗██████╗ ██╗      █████╗  ██████╗███████╗    ██████╗ ██████╗ ████████╗
  ██╔══██╗██╔════╝██╔══██╗██║     ██╔══██╗██╔════╝██╔════╝    ██╔══██╗██╔══██╗╚══██╔══╝
  ██████╔╝█████╗  ██████╔╝██║     ███████║██║     █████╗      ██████╔╝██║  ██║   ██║
  ██╔══██╗██╔══╝  ██╔══██╗██║     ██╔══██║██║     ██╔══╝      ██╔══██╗██║  ██║   ██║
  ██║  ██║███████╗██║  ██║███████╗██║  ██║╚██████╗███████╗    ██████╔╝██████╔╝   ██║
  ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝ ╚═════╝╚══════╝    ╚═════╝ ╚═════╝    ╚═╝
"""

CHANNEL_LINK_REGEX = re.compile(
    r"https?://t\.me/(?:c/(\d+)|([a-zA-Z0-9_]+))/(\d+)"
)

def parse_telegram_link(url: str) -> Optional[Tuple[int | str, int]]:
    """
    Parse a Telegram message link into (chat_id_or_username, message_id).
    Supports:
    - https://t.me/channel/100 -> ("channel", 100)
    - https://t.me/c/1234567890/100 -> (-1001234567890, 100)
    """
    match = CHANNEL_LINK_REGEX.match(url.strip())
    if not match:
        return None

    private_id, public_username, message_id = match.groups()
    msg_id = int(message_id)

    if private_id:
        # Private channels/supergroups start with -100 in Pyrogram
        chat_id = int(f"-100{private_id}")
        return chat_id, msg_id
    elif public_username:
        return public_username, msg_id

    return None

def format_time(seconds: float) -> str:
    """Format seconds into HH:MM:SS format."""
    total_sec = int(seconds)
    hours, remainder = divmod(total_sec, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"

def render_progress_bar(current: int, total: int, length: int = 10) -> str:
    """Render an ASCII progress bar."""
    if total <= 0:
        return "░" * length
    fraction = min(max(current / total, 0.0), 1.0)
    filled_length = int(round(length * fraction))
    bar = "█" * filled_length + "░" * (length - filled_length)
    return bar
