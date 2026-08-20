import pytest
from pyrogram.enums import MessageEntityType
from pyrogram.types import MessageEntity, Message
from bot.services.replace_engine import ReplaceEngine

def test_replace_text_basic():
    msg = Message(
        id=1,
        caption="Check out Crunchyroll for anime!",
        caption_entities=[]
    )
    targets = ["Crunchyroll"]
    replacement = "AniZone"
    changed, new_text, new_entities = ReplaceEngine.process_message_caption(msg, targets, replacement)

    assert changed is True
    assert new_text == "Check out AniZone for anime!"

def test_replace_domain_url_preserving_path():
    text = "👉 https://anizoneflix-2ldo.onrender.com/anime/rising-of-the-shield-hero-multi-audio"
    msg = Message(id=1, caption=text, caption_entities=[])
    targets = ["https://anizoneflix-2ldo.onrender.com"]
    replacement = "https://anizoneflix-u00w.onrender.com"

    changed, new_text, _ = ReplaceEngine.process_message_caption(msg, targets, replacement)
    assert changed is True
    assert new_text == "👉 https://anizoneflix-u00w.onrender.com/anime/rising-of-the-shield-hero-multi-audio"

def test_text_link_entity_rehyperlink():
    # Bold text and text_link entity
    text = "Watch anime here!"
    entities = [
        MessageEntity(type=MessageEntityType.BOLD, offset=0, length=5),
        MessageEntity(type=MessageEntityType.TEXT_LINK, offset=6, length=10, url="https://olddomain.com/page")
    ]
    msg = Message(id=1, caption=text, caption_entities=entities)
    targets = ["olddomain.com"]
    replacement = "newdomain.com"

    changed, new_text, new_entities = ReplaceEngine.process_message_caption(msg, targets, replacement)
    assert changed is True
    assert new_text == "Watch anime here!" # text unchanged
    assert len(new_entities) == 2
    assert new_entities[1].url == "https://newdomain.com/page"

def test_entity_offset_adjustment():
    text = "Old Text and Bold Text"
    # "Old Text" (len 8) -> replaced with "Super Long New Text" (len 19) (+11 delta)
    # "Bold Text" was at offset 13
    entities = [
        MessageEntity(type=MessageEntityType.BOLD, offset=13, length=9)
    ]
    msg = Message(id=1, text=text, entities=entities)
    targets = ["Old Text"]
    replacement = "Super Long New Text"

    changed, new_text, new_entities = ReplaceEngine.process_message_caption(msg, targets, replacement)
    assert changed is True
    assert new_text == "Super Long New Text and Bold Text"
    assert new_entities[0].offset == 24
    assert new_entities[0].length == 9
