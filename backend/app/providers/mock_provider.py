
import uuid

from app.providers.base import AIProvider


class MockProvider(AIProvider):

    def generate_image(self, description: str, context: dict) -> dict:

        return {
            "status": "completed",
            "output": {
                "asset_id": "mock-image-" + str(uuid.uuid4())[:8],
                "description": description,
                "provider": "mock"
            }
        }

    def generate_video(self, description: str, context: dict) -> dict:

        source_image = None

        for result in context.values():

            output = result.get("output", {})

            if output.get("asset_id", "").startswith("mock-image-"):
                source_image = output["asset_id"]

        return {
            "status": "completed",
            "output": {
                "asset_id": "mock-video-" + str(uuid.uuid4())[:8],
                "source_image": source_image,
                "description": description,
                "provider": "mock"
            }
        }
