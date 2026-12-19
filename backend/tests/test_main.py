
from io import BytesIO

import pytest
from PIL import Image
from fastapi.testclient import TestClient

import app.main as main_module
from app.main import app, conversation_manager
from app.agents import router

from fastapi.testclient import TestClient

from app.main import app, conversation_manager
from app.agents import router


client = TestClient(app)


def test_chat_generates_then_edits_image(monkeypatch):

    conversation = conversation_manager.create_conversation()
    conversation_id = conversation["conversation_id"]

    calls = []

    def mock_generate_image(description, context):

        calls.append("image_generate")

        return {
            "status": "completed",
            "output": {
                "asset_id": "test-image-001",
                "url": "/generated/test-image-001.png",
                "description": description,
                "provider": "mock"
            }
        }

    def mock_edit_image(description, context):

        calls.append("image_edit")

        current_image = context["current_image"]

        assert current_image["asset_id"] == "test-image-001"

        return {
            "status": "completed",
            "output": {
                "asset_id": "test-edit-001",
                "url": "/generated/test-edit-001.png",
                "description": description,
                "provider": "mock",
                "source_asset_id": current_image["asset_id"]
            }
        }

    monkeypatch.setattr(
        router,
        "get_tool",
        lambda name: {
            "image_generate": mock_generate_image,
            "image_edit": mock_edit_image
        }[name]
    )

    # Generate the first image.
    response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={"message": "Create an advertisement for running shoes"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["execution"]["status"] == "completed"
    assert data["conversation"]["current_image"]["asset_id"] == "test-image-001"

    # Edit the generated image.
    response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={"message": "Change the background to blue"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["execution"]["status"] == "completed"
    assert data["conversation"]["current_image"]["asset_id"] == "test-edit-001"

    # Both images should remain in conversation history.
    assert len(data["conversation"]["images"]) == 2

    assert calls == ["image_generate", "image_edit"]

    # Assistant should confirm editing, not generation.
    assert "edited successfully" in (
        data["conversation"]["messages"][-1]["content"]
    ).lower()



def test_repeated_edits_use_latest_image(monkeypatch):

    conversation = conversation_manager.create_conversation()
    conversation_id = conversation["conversation_id"]

    edit_sources = []

    def mock_generate_image(description, context):
        return {
            "status": "completed",
            "output": {
                "asset_id": "image-original",
                "url": "/generated/original.png",
                "provider": "mock"
            }
        }

    def mock_edit_image(description, context):

        source_id = context["current_image"]["asset_id"]
        edit_sources.append(source_id)

        return {
            "status": "completed",
            "output": {
                "asset_id": f"edited-{len(edit_sources)}",
                "url": f"/generated/edited-{len(edit_sources)}.png",
                "source_asset_id": source_id,
                "provider": "mock"
            }
        }

    monkeypatch.setattr(
        router,
        "get_tool",
        lambda name: {
            "image_generate": mock_generate_image,
            "image_edit": mock_edit_image
        }[name]
    )

    # Generate original image.
    response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={"message": "Create an advertisement for running shoes"}
    )
    assert response.status_code == 200

    # First edit.
    response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={"message": "Change the background to blue"}
    )
    assert response.status_code == 200

    # Second edit.
    response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={"message": "Make the shoes brighter"}
    )
    assert response.status_code == 200

    data = response.json()

    assert edit_sources == [
        "image-original",
        "edited-1"
    ]

    assert data["conversation"]["current_image"]["asset_id"] == "edited-2"
    assert len(data["conversation"]["images"]) == 3


def test_edit_without_image_then_generate_image(monkeypatch):

    conversation = conversation_manager.create_conversation()
    conversation_id = conversation["conversation_id"]

    generated_prompts = []

    def mock_generate_image(description, context):
        generated_prompts.append(description)

        return {
            "status": "completed",
            "output": {
                "asset_id": "image-after-clarification",
                "url": "/generated/clarification.png",
                "description": description,
                "provider": "mock"
            }
        }

    monkeypatch.setattr(
        router,
        "get_tool",
        lambda name: {
            "image_generate": mock_generate_image
        }[name]
    )

    # First, request an edit without an existing image.
    response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={"message": "Change the background to blue"}
    )

    assert response.status_code == 200

    first_data = response.json()

    assert first_data["conversation"]["pending_type"] == "image_required"
    assert first_data["conversation"]["current_image"] is None

    # Now provide a generation request in response to clarification.
    response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={"message": "Generate an image of running shoes"}
    )

    assert response.status_code == 200

    data = response.json()
    updated_conversation = data["conversation"]

    assert len(generated_prompts) == 1
    assert "running shoes" in generated_prompts[0].lower()

    assert updated_conversation["current_image"]["asset_id"] == (
        "image-after-clarification"
    )

    assert len(updated_conversation["images"]) == 1
    assert updated_conversation["pending_request"] is None
    assert updated_conversation["pending_type"] is None



def test_product_clarification_then_image_generation(monkeypatch):

    conversation = conversation_manager.create_conversation()
    conversation_id = conversation["conversation_id"]

    generated_descriptions = []

    def mock_generate_image(description, context):
        generated_descriptions.append(description)

        return {
            "status": "completed",
            "output": {
                "asset_id": "clarified-product-image",
                "url": "/generated/clarified-product.png",
                "description": description,
                "provider": "mock"
            }
        }

    monkeypatch.setattr(
        router,
        "get_tool",
        lambda name: mock_generate_image
    )

    # First message: product is unclear.
    response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={"message": "Create an advertisement for my product"}
    )

    assert response.status_code == 200
    assert response.json()["requires_clarification"] is True

    # Second message: user clarifies the product.
    response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={"message": "Running shoes"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["execution"]["status"] == "completed"
    assert data["conversation"]["current_image"]["asset_id"] == (
        "clarified-product-image"
    )
    assert len(data["conversation"]["images"]) == 1
    assert data["conversation"]["pending_request"] is None
    assert generated_descriptions
    assert "running shoes" in generated_descriptions[0].lower()



def create_test_image(image_format="PNG"):
    buffer = BytesIO()

    image = Image.new("RGB", (100, 100), color="red")
    image.save(buffer, format=image_format)

    buffer.seek(0)
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("image_format", "content_type"),
    [
        ("PNG", "image/png"),
        ("JPEG", "image/jpeg"),
        ("WEBP", "image/webp"),
    ],
)
def test_upload_image_success(
    image_format,
    content_type,
    tmp_path,
    monkeypatch
):
    conversation = conversation_manager.create_conversation()
    conversation_id = conversation["conversation_id"]

    monkeypatch.setattr(
        main_module,
        "GENERATED_DIR",
        tmp_path
    )

    image_bytes = create_test_image(image_format)

    response = client.post(
        f"/conversations/{conversation_id}/images",
        files={
            "file": (
                f"test.{image_format.lower()}",
                image_bytes,
                content_type
            )
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"

    uploaded_image = data["image"]

    assert uploaded_image["provider"] == "upload"
    assert uploaded_image["content_type"] == "image/png"
    assert uploaded_image["url"].startswith("/generated/uploaded_")
    assert uploaded_image["file_size"] > 0

    # The uploaded image must become the current image.
    updated_conversation = data["conversation"]

    assert updated_conversation["current_image"]["asset_id"] == (
        uploaded_image["asset_id"]
    )

    assert len(updated_conversation["images"]) == 1

    # Confirm the normalized PNG was actually saved.
    filename = uploaded_image["url"].split("/")[-1]
    saved_file = tmp_path / filename

    assert saved_file.is_file()

    with Image.open(saved_file) as saved_image:
        assert saved_image.format == "PNG"
        assert saved_image.size == (100, 100)


def test_upload_rejects_unsupported_content_type(tmp_path):
    conversation = conversation_manager.create_conversation()
    conversation_id = conversation["conversation_id"]

    response = client.post(
        f"/conversations/{conversation_id}/images",
        files={
            "file": (
                "test.gif",
                b"fake image",
                "image/gif"
            )
        }
    )

    assert response.status_code == 415


def test_upload_rejects_invalid_image_data():
    conversation = conversation_manager.create_conversation()
    conversation_id = conversation["conversation_id"]

    response = client.post(
        f"/conversations/{conversation_id}/images",
        files={
            "file": (
                "fake.png",
                b"this is not a real image",
                "image/png"
            )
        }
    )

    assert response.status_code == 400


def test_upload_rejects_oversized_file():
    conversation = conversation_manager.create_conversation()
    conversation_id = conversation["conversation_id"]

    oversized_data = b"x" * (10 * 1024 * 1024 + 1)

    response = client.post(
        f"/conversations/{conversation_id}/images",
        files={
            "file": (
                "large.png",
                oversized_data,
                "image/png"
            )
        }
    )

    assert response.status_code == 413


def test_upload_rejects_missing_conversation():
    response = client.post(
        "/conversations/nonexistent-conversation/images",
        files={
            "file": (
                "test.png",
                create_test_image(),
                "image/png"
            )
        }
    )

    assert response.status_code == 404
