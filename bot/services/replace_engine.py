import re
from typing import List, Tuple, Optional
from pyrogram.enums import MessageEntityType
from pyrogram.types import MessageEntity, Message
from bot.utils.logger import logger

class ReplaceEngine:
    """
    Engine to perform exact text replacements, domain/URL substring replacements,
    re-hyperlinking matching text_link entities, and adjusting entity offsets safely.
    """

    @staticmethod
    def _replace_text_or_url(text: str, target: str, replacement: str) -> str:
        """
        Replace target in text.
        If target is a domain or URL base (e.g. 'domain.com' or 'https://domain.com'),
        replace domain/URL base in occurrences while preserving trailing paths.
        E.g.
        target = 'https://anizoneflix-2ldo.onrender.com'
        replacement = 'https://anizoneflix-u00w.onrender.com'
        text = '👉 https://anizoneflix-2ldo.onrender.com/anime/shield-hero'
        result = '👉 https://anizoneflix-u00w.onrender.com/anime/shield-hero'
        """
        if not target or target not in text:
            return text

        # Exact substring replacement covers exact text, domains, URLs preserving trailing paths
        return text.replace(target, replacement)

    @classmethod
    def process_message_caption(
        cls, message: Message, targets: List[str], replacement: str
    ) -> Tuple[bool, Optional[str], Optional[List[MessageEntity]]]:
        """
        Processes a Pyrogram Message.
        Extracts caption (or text), applies replacement on matching targets,
        re-hyperlinks matching text_link entities, shifts entities, and returns
        (has_changed, new_text, new_entities).
        """
        # Determine text or caption
        is_caption = message.caption is not None
        original_text = message.caption if is_caption else message.text
        entities = message.caption_entities if is_caption else message.entities

        if not original_text:
            return False, None, None

        has_changed = False
        current_text = original_text
        current_entities: List[MessageEntity] = [
            MessageEntity(
                type=e.type,
                offset=e.offset,
                length=e.length,
                url=e.url,
                user=e.user,
                language=e.language,
                custom_emoji_id=e.custom_emoji_id
            )
            for e in (entities or [])
        ]

        # 1. First process TEXT_LINK entities (re-hyperlink if URL matches target)
        for entity in current_entities:
            if entity.type == MessageEntityType.TEXT_LINK and entity.url:
                for target in targets:
                    if target in entity.url:
                        new_url = entity.url.replace(target, replacement)
                        if new_url != entity.url:
                            entity.url = new_url
                            has_changed = True

        # 2. Next process text replacements and recalculate entity offsets
        for target in targets:
            if target not in current_text:
                continue

            # Perform iterative replacements while adjusting entity offsets
            start_pos = 0
            while True:
                idx = current_text.find(target, start_pos)
                if idx == -1:
                    break

                # Perform single replacement at idx
                current_text = current_text[:idx] + replacement + current_text[idx + len(target):]
                has_changed = True

                length_delta = len(replacement) - len(target)

                # Adjust entities
                if length_delta != 0:
                    for entity in current_entities:
                        # Entity starts after the replacement point -> shift offset
                        if entity.offset >= idx + len(target):
                            entity.offset += length_delta
                        # Entity overlaps with the replacement
                        elif entity.offset <= idx and (entity.offset + entity.length) >= (idx + len(target)):
                            entity.length += length_delta

                start_pos = idx + len(replacement)

        if not has_changed:
            return False, None, None

        return True, current_text, current_entities
