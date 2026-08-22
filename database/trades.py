import uuid
import time
from typing import Optional, Dict, Any
from database.mongodb import Database

class TradesDAO:
    def __init__(self, db: Database):
        self.db = db

    async def create_trade_request(
        self,
        sender_id: int,
        sender_name: str,
        receiver_id: int,
        receiver_name: str
    ) -> Dict[str, Any]:
        trade_id = str(uuid.uuid4())

        trade_doc = {
            "trade_id": trade_id,
            "sender_id": sender_id,
            "sender_name": sender_name,
            "sender_pokemon": None,
            "sender_confirmed": False,
            "receiver_id": receiver_id,
            "receiver_name": receiver_name,
            "receiver_pokemon": None,
            "receiver_confirmed": False,
            "status": "pending_acceptance", # pending_acceptance, active, completed, cancelled, expired
            "created_at": time.time(),
            "updated_at": time.time()
        }

        await self.db.trades.insert_one(trade_doc)
        return trade_doc

    async def get_trade(self, trade_id: str) -> Optional[Dict[str, Any]]:
        return await self.db.trades.find_one({"trade_id": trade_id})

    async def get_active_trade_for_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        return await self.db.trades.find_one({
            "$or": [{"sender_id": user_id}, {"receiver_id": user_id}],
            "status": {"$in": ["pending_acceptance", "active"]}
        })

    async def accept_trade_request(self, trade_id: str) -> bool:
        res = await self.db.trades.update_one(
            {"trade_id": trade_id, "status": "pending_acceptance"},
            {
                "$set": {
                    "status": "active",
                    "updated_at": time.time()
                }
            }
        )
        return res.modified_count > 0

    async def set_trade_pokemon(self, trade_id: str, user_id: int, pokemon_instance: Dict[str, Any]) -> bool:
        trade = await self.get_trade(trade_id)
        if not trade or trade["status"] != "active":
            return False

        if user_id == trade["sender_id"]:
            field = "sender_pokemon"
        elif user_id == trade["receiver_id"]:
            field = "receiver_pokemon"
        else:
            return False

        res = await self.db.trades.update_one(
            {"trade_id": trade_id, "status": "active"},
            {
                "$set": {
                    field: pokemon_instance,
                    "sender_confirmed": False,
                    "receiver_confirmed": False,
                    "updated_at": time.time()
                }
            }
        )
        return res.modified_count > 0

    async def confirm_trade(self, trade_id: str, user_id: int) -> Dict[str, Any]:
        trade = await self.get_trade(trade_id)
        if not trade or trade["status"] != "active":
            return {"success": False, "both_confirmed": False}

        sender_confirmed = trade["sender_confirmed"]
        receiver_confirmed = trade["receiver_confirmed"]

        if user_id == trade["sender_id"]:
            sender_confirmed = True
        elif user_id == trade["receiver_id"]:
            receiver_confirmed = True
        else:
            return {"success": False, "both_confirmed": False}

        both_confirmed = sender_confirmed and receiver_confirmed

        await self.db.trades.update_one(
            {"trade_id": trade_id, "status": "active"},
            {
                "$set": {
                    "sender_confirmed": sender_confirmed,
                    "receiver_confirmed": receiver_confirmed,
                    "updated_at": time.time()
                }
            }
        )

        return {"success": True, "both_confirmed": both_confirmed}

    async def cancel_trade(self, trade_id: str) -> bool:
        res = await self.db.trades.update_one(
            {"trade_id": trade_id, "status": {"$in": ["pending_acceptance", "active"]}},
            {
                "$set": {
                    "status": "cancelled",
                    "updated_at": time.time()
                }
            }
        )
        return res.modified_count > 0

    async def complete_trade(self, trade_id: str) -> bool:
        res = await self.db.trades.update_one(
            {"trade_id": trade_id, "status": "active"},
            {
                "$set": {
                    "status": "completed",
                    "updated_at": time.time()
                }
            }
        )
        return res.modified_count > 0

    async def clean_expired_trades(self, max_age_seconds: int = 180):
        cutoff = time.time() - max_age_seconds
        await self.db.trades.update_many(
            {"status": {"$in": ["pending_acceptance", "active"]}, "updated_at": {"$lt": cutoff}},
            {"$set": {"status": "expired"}}
        )
