
from app.conversations.manager import ConversationManager


def test_create_conversation():
    manager = ConversationManager()

    conversation = manager.create_conversation()

    assert conversation["conversation_id"]
    assert conversation["messages"] == []
    assert conversation["images"] == []
    assert conversation["current_image"] is None


def test_add_message():
    manager = ConversationManager()
    conversation = manager.create_conversation()

    message = manager.add_message(
        conversation["conversation_id"],
        "user",
        "Create a premium sports shoe advertisement"
    )

    assert message["role"] == "user"
    assert message["content"] == "Create a premium sports shoe advertisement"
    assert len(conversation["messages"]) == 1


def test_get_conversation():
    manager = ConversationManager()
    conversation = manager.create_conversation()

    result = manager.get_conversation(
        conversation["conversation_id"]
    )

    assert result == conversation


def test_invalid_conversation():
    manager = ConversationManager()

    try:
        manager.add_message("invalid-id", "user", "Hello")
        assert False
    except ValueError:
        assert True


def test_add_image():
    manager = ConversationManager()
    conversation = manager.create_conversation()

    image = {
        "asset_id": "image-123",
        "url": "/generated/image-123.png",
        "description": "Premium sports shoe advertisement"
    }

    result = manager.add_image(
        conversation["conversation_id"],
        image
    )

    assert result == image
    assert len(conversation["images"]) == 1
    assert conversation["images"][0] == image
    assert conversation["current_image"] == image


def test_latest_image_becomes_current_image():
    manager = ConversationManager()
    conversation = manager.create_conversation()

    first_image = {"asset_id": "image-1", "url": "/generated/1.png"}
    second_image = {"asset_id": "image-2", "url": "/generated/2.png"}

    manager.add_image(conversation["conversation_id"], first_image)
    manager.add_image(conversation["conversation_id"], second_image)

    assert len(conversation["images"]) == 2
    assert conversation["current_image"] == second_image
