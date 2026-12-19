
from app.providers.registry import get_image_provider


def generate_image(description: str, context: dict) -> dict:

    # Step 1: Get the configured image provider
    provider = get_image_provider()

    # Step 2: Generate the image
    result = provider.generate_image(
        description,
        context
    )

    # Step 3: Preserve the agent tool name
    result["tool"] = "image_generate"

    return result
