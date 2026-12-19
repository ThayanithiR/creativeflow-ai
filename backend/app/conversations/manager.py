
import uuid
from datetime import datetime, timezone


class ConversationManager:
    def __init__(self):
        self.conversations = {}

    def create_conversation(self) -> dict:
        conversation_id = str(uuid.uuid4())

        conversation = {
            "conversation_id": conversation_id,
            "messages": [],
            "images": [],
            "current_image": None,
            "pending_request": None,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }

        self.conversations[conversation_id] = conversation

        return conversation

    def get_conversation(self, conversation_id: str) -> dict | None:
        return self.conversations.get(conversation_id)

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str
    ) -> dict:
        conversation = self.get_conversation(conversation_id)

        if conversation is None:
            raise ValueError("Conversation not found")

        if role not in ["user", "assistant"]:
            raise ValueError("Invalid message role")

        message = {
            "message_id": str(uuid.uuid4()),
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        conversation["messages"].append(message)
        conversation["updated_at"] = message["timestamp"]

        return message

    def add_image(
        self,
        conversation_id: str,
        image: dict
    ) -> dict:
        conversation = self.get_conversation(conversation_id)

        if conversation is None:
            raise ValueError("Conversation not found")

        conversation["images"].append(image)
        conversation["current_image"] = image
        conversation["updated_at"] = datetime.now(timezone.utc).isoformat()

        return image
