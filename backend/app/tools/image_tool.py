
from app.providers.registry import get_provider


def generate_image(description: str, context: dict) -> dict:

    # Step 1: Get the configured AI provider
    provider = get_provider()

    # Step 2: Ask the provider to generate an image
    result = provider.generate_image(
        description,
        context
    )

    # Step 3: Preserve the tool name expected by the agent
    result["tool"] = "image_generate"

    # Step 4: Return the provider result
    return result
