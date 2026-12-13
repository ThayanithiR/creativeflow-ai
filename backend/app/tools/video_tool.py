
from app.providers.registry import get_provider


def generate_video(description: str, context: dict) -> dict:

    # Step 1: Get the configured AI provider
    provider = get_provider()

    # Step 2: Ask the provider to generate a video
    result = provider.generate_video(
        description,
        context
    )

    # Step 3: Preserve the tool name expected by the agent
    result["tool"] = "video_generate"

    # Step 4: Return the provider result
    return result
