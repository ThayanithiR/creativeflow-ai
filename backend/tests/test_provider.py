
import pytest
from app.providers.base import AIProvider
from app.providers.mock_provider import MockProvider
from app.providers.registry import get_provider


def test_mock_provider_implements_interface():

    provider = MockProvider()

    assert isinstance(provider, AIProvider)


def test_mock_image_generation():

    provider = MockProvider()

    result = provider.generate_image(
        "Premium sports shoe advertisement",
        {}
    )

    assert result["status"] == "completed"
    assert result["output"]["asset_id"].startswith("mock-image-")


def test_mock_video_generation():

    provider = MockProvider()

    result = provider.generate_video(
        "Create a sports shoe promotional video",
        {
            "task_1": {
                "status": "completed",
                "output": {
                    "asset_id": "mock-image-001"
                }
            }
        }
    )

    assert result["status"] == "completed"
    assert result["output"]["asset_id"].startswith("mock-video-")
    assert result["output"]["source_image"] == "mock-image-001"


def test_provider_registry_defaults_to_mock(monkeypatch):

    monkeypatch.delenv("AI_PROVIDER", raising=False)

    provider = get_provider()

    assert isinstance(provider, MockProvider)



def test_provider_registry_selects_mock_from_environment(monkeypatch):

    monkeypatch.setenv("AI_PROVIDER", "mock")

    provider = get_provider()

    assert isinstance(provider, MockProvider)


def test_provider_registry_rejects_unsupported_provider(monkeypatch):

    monkeypatch.setenv("AI_PROVIDER", "fal")

    with pytest.raises(ValueError, match="Unsupported AI provider"):
        get_provider()
