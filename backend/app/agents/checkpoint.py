
from datetime import datetime, timezone


class CheckpointManager:

    def __init__(self):
        self.storage = {}

    def save(self, execution_id: str, state: dict):

        checkpoint = {
            "execution_id": execution_id,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "state": state
        }

        self.storage[execution_id] = checkpoint

        return checkpoint

    def load(self, execution_id: str):

        return self.storage.get(execution_id)

    def delete(self, execution_id: str):

        self.storage.pop(execution_id, None)
