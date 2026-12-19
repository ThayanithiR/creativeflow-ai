
from app.providers.registry import get_image_provider


def edit_image(description: str, context: dict) -> dict:

    provider = get_image_provider()

    if not hasattr(provider, "edit_image"):
        raise NotImplementedError(
            "The configured image provider does not support editing."
        )

    result = provider.edit_image(description, context)
    result["tool"] = "image_edit"

    return result
