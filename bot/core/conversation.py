from typing import Dict, Any, Optional

class ConversationState:
    """In-memory step tracker for batch workflow."""

    def __init__(self):
        self.user_states: Dict[int, Dict[str, Any]] = {}

    def get_state(self, user_id: int) -> Optional[Dict[str, Any]]:
        return self.user_states.get(user_id)

    def set_step(self, user_id: int, step: str, data: Optional[Dict[str, Any]] = None):
        if user_id not in self.user_states:
            self.user_states[user_id] = {"step": step, "targets": []}
        else:
            self.user_states[user_id]["step"] = step

        if data:
            self.user_states[user_id].update(data)

    def add_target(self, user_id: int, target: str):
        if user_id in self.user_states:
            if "targets" not in self.user_states[user_id]:
                self.user_states[user_id]["targets"] = []
            self.user_states[user_id]["targets"].append(target)

    def clear(self, user_id: int):
        self.user_states.pop(user_id, None)

conversation_manager = ConversationState()
